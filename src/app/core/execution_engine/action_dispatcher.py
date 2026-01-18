from repository.containers import AllDBContainer
from repository.base import UnitOfWork,DBManagerInterface
from core.execution_engine.execution_service import ExecutionService

from broker.interface import BrokerInterface
from constants.order import Side
from models.memory import (
    PlaceNormalOrder,
    PlaceDiscretionaryOrderRequest,
    PlaceDiscretionaryOrder,
    PlaceOCOTrigger,
    
    UpdateNormalOrder,
    UpdateDiscretionaryOrderRequest,

    CancelNormalOrder,
    CancelDiscretionaryOrderRequest,
    CancelOCOTrigger,
    TransitionSnapshot,
    ActionRequest,
    ActionRecord
)

from dataclasses import asdict
from dtos.persistence import UpdateActionRecordDTO,UpdateDecisionRecordDTO

from constants.agent import ActionStatus,DecisionStatus


from errors.errors import InternalNonCrashError,InternalCrashError,NonCrashError,InternalInvalidRequestError,InsufficientCapitalError,ReservationExhaustedError
from errors.handler import handle_non_retryable_error

from typing import List
from core.time import Clock
from core.execution_engine.reservation_manager import ReservationManager
from utils.logger import logger
# cp
class ActionDispatcher:

    def __init__(
        self,
        db_manager:DBManagerInterface,
        db: AllDBContainer,
        broker: BrokerInterface,
        reservation_manager:ReservationManager
    ):  
        self.db_manager=self.db_manager
        self.db = db
        self.reservation_manager=reservation_manager
        self.executor = ExecutionService(
            broker=broker,
            db_manager=db_manager,
            db=db
        )

    # -----------------------------------------------------
    # 1. PUBLIC API – Executes a batch of actions in order
    # -----------------------------------------------------
    def execute_actions(self, decision_id: int):
            """
            Orchestrates action execution. 
            Safe for initial runs and automated recovery.
            """
            # 1. Fetch State
            with UnitOfWork(self.db_manager) as uow:
                decision = self.db.decision_record.get_by_id_for_update(id=decision_id, uow=uow)

                # Prevent double-processing if already in a terminal state
                if decision.status in [DecisionStatus.SUCCESS, DecisionStatus.FAILURE, DecisionStatus.EXPIRED]:
                    return

                actions = self.db.action_record.find_all_by_decision_id(
                    decision_id=decision_id,
                    order_by="execution_order",
                    uow=uow
                )

                # --- CRITICAL RECOVERY CHECK ---
                # If we crashed after all actions finished but before the decision was marked SUCCESS
                if all(a.status == ActionStatus.SUCCESS for a in actions):
                    self._finalize_decision(decision_id, DecisionStatus.SUCCESS)
                    return
                
                if any(a.status==DecisionStatus.FAILURE for a in actions):
                    self._finalize_decision(decision_id, DecisionStatus.FAILURE)
                    return


                # --- EXPIRY CHECK ---
                # Only expire if there is actual work (PENDING actions) left to do
                if decision.expiry < Clock.now():
                    self._finalize_decision(decision_id, DecisionStatus.EXPIRED)
                    return
            

                if any(a.status == ActionStatus.SKIPPED for a in actions):
                    # This is your "Bug Detector"
                    # If something is skipped but no failure was recorded, 
                    # the state is corrupt.
                    raise InternalCrashError(
                        "Action Dispatcher", 
                        f"Data Corruption: Action is SKIPPED but no failure recorded or no expiration for Decision {decision_id}"
                    )

                # Mark as INPROGRESS if it was PENDING
                if decision.status == DecisionStatus.PENDING:
                    self.db.decision_record.update_by_id(
                        id=decision_id,
                        data=UpdateDecisionRecordDTO(status=DecisionStatus.INPROGRESS),
                        uow=uow
                    )

            # 2. Execution Loop
            for action in actions:
                if action.status == ActionStatus.SUCCESS:
                    continue

                if action.status in (ActionStatus.PENDING):
                    try:
                        # Actual execution (API calls/Logic)
                        # This method must handle its own UOW to mark the action SUCCESS
                        self._execute_single_action(action)
                    except NonCrashError as e:
                        # Capture the runtime error and stop the chain
                        self._finalize_decision(decision_id, DecisionStatus.FAILURE)
                        raise e
                else:
                    raise InternalCrashError("Action  Dispatcher:execute actions",f"Invalid action status:{action.status}")
  

            # 3. Finalize Success
            # Reaching here means all actions in the loop are now SUCCESS
            self._finalize_decision(decision_id, DecisionStatus.SUCCESS)

    def _finalize_decision(self, decision_id: int, status: DecisionStatus):
        """Atomic update of the decision and cleanup of remaining actions."""
        with UnitOfWork(self.db_manager) as uow:
            # Final lock to prevent race conditions during state transition
            record = self.db.decision_record.get_by_id_for_update(id=decision_id, uow=uow)
            if record.status in [DecisionStatus.SUCCESS, DecisionStatus.FAILURE, DecisionStatus.EXPIRED]:
                return

            self.db.decision_record.update_by_id(
                id=decision_id,
                data=UpdateDecisionRecordDTO(status=status),
                uow=uow
            )

            # Clean up pending actions if we failed or expired
            if status in [DecisionStatus.FAILURE, DecisionStatus.EXPIRED]:
                error_msg = "Sequence interrupted" if status == DecisionStatus.FAILURE else "Window expired"
                self._mark_remaining_actions_skipped(decision_id, error_msg, uow)

    def _mark_remaining_actions_skipped(self, decision_id: int, msg: str, uow):
        actions = self.db.action_record.find_by_decision_id(decision_id=decision_id,order_by="execution_order", uow=uow)
        for action in actions:
            if action.status == ActionStatus.PENDING:
                self.db.action_record.update_by_id(
                    id=action.id,
                    data=UpdateActionRecordDTO(
                        status=ActionStatus.SKIPPED,
                        error_msg=msg,
                        completed_at=Clock.now()
                    ),
                    uow=uow
                )
        
    def _execute_action_with_reservation_policy(self, action: ActionRecord, trade_position_id: int):
            MAX_RETRIES = 1
            
            for attempt in range(MAX_RETRIES + 1):
                try:
                    # We attempt the core execution
                    return self._execute_single_action(action)

                except (ReservationExhaustedError, InsufficientCapitalError) as e:
                    # Both errors require deactivating the reservation
                    with UnitOfWork(self.db_manager) as uow:
                        self.reservation_manager.deactivate_reservation(
                            trade_position_id=trade_position_id,
                            uow=uow
                        )
                    
                    # Logic for Retry vs. Raise
                    if isinstance(e, ReservationExhaustedError) and attempt < MAX_RETRIES:
                        # Soft failure: Log and retry
                        logger.warning(f"Reservation exhausted for {trade_position_id}, retrying... (Attempt {attempt + 1})")
                        continue 
                    
                    # Hard failure or last retry attempt: Raise and stop
                    raise e

                

    # -----------------------------------------------------
    # 2. EXECUTE SINGLE ACTION
    # -----------------------------------------------------
    def _execute_single_action(self, action:ActionRecord):
        with UnitOfWork(self.db_manager) as uow:

            request = action.request

            pre_state = self._load_pre_state_if_needed(request, uow)
            if pre_state is not None:
                pre_state=asdict(pre_state)

            action.transition.pre_state=pre_state

            self.db.action_record.update_by_id(
                id=action.id,
                data=UpdateActionRecordDTO(
                    status=ActionStatus.INPROGRESS,
                    transition=action.transition,
                ),
                uow=uow,
                
            )
        
        # 2. External Execution (NO DB TRANSACTION HERE)
        # This prevents holding DB locks during network latency.
        try:
            post_state = self._dispatch_action(action=action)
        except Exception as e:
            # Handle specifically if you want to record the partial state
            raise e
        
        
        with UnitOfWork(self.db_manager) as uow:

            if post_state is not None:
                post_state=asdict(post_state)

            action.transition.post_state=post_state

            self.db.action_record.update_by_id(
                id=action.id,
                data=UpdateActionRecordDTO(
                    status=ActionStatus.SUCCESS,
                    transition=action.transition,
                    completed_at=Clock.now()
                ),
                uow=uow,    
            )

    # -----------------------------------------------------
    # 3. LOAD PRE-STATE FOR UPDATE/CANCEL ACTIONS
    # -----------------------------------------------------
    def _load_pre_state_if_needed(self, request: ActionRequest, uow):
        CANCEL = (
            CancelNormalOrder,
            CancelDiscretionaryOrderRequest,
            CancelOCOTrigger
        )

        if not isinstance(request, CANCEL):
            return None

        if isinstance(request,CancelNormalOrder):
            return self.db.normal_order.get_by_id(
                id=request.id, uow=uow
            )

        if isinstance(request, CancelDiscretionaryOrderRequest):
            return self.db.discretionary_order_request.get_by_id(
                id=request.id, uow=uow
            )

        return self.db.oco_trigger.get_by_id(id=request.id,uow=uow)

    # -----------------------------------------------------
    # 4. REQUEST ROUTER
    # -----------------------------------------------------
    def _dispatch_action(self,action:ActionRecord):
        
        request=action.request

        # ---------- PLACE ----------
        if isinstance(request,PlaceNormalOrder):
            return self.executor.place_normal_order(action=action)
        
        if isinstance(request,PlaceDiscretionaryOrderRequest):
            return self.executor.place_dr_request(action=action)
        
        if isinstance(request, PlaceOCOTrigger):
            return self.executor.place_oco_trigger(action=action)
        

        # ---------- CANCEL ----------

        if isinstance(request, CancelNormalOrder):
            return self.executor.cancel_normal_order(action=action)

        if isinstance(request, CancelDiscretionaryOrderRequest):
            return self.executor.cancel_discretionary_request(action=action)
        
        if isinstance(request,CancelOCOTrigger):
            return self.executor.cancel_oco_trigger(action=action)


            
        # ---------- UNKNOWN ----------
        raise InternalInvalidRequestError(
            "Action Dispatch Error",
            f"Unknown request type: {type(request).__name__}"
        )

            


            # ---------- DISCRETIONARY ORDER EXECUTION ----------
            # if isinstance(request, PlaceDiscretionaryOrder):
            #     if request.side == Side.BUY:
            #         return ex.place_discretionary_buy_order(trade_position_id, request)
            #     return ex.place_normal_or_discretionary_sell_order(trade_position_id, request)

            # ---------- TRIGGERS ----------

            # if isinstance(request, UpdateTrigger):
            #     return ex.update_trigger(trade_position_id, request)
            # if isinstance(request, CancelTrigger):
            #     return ex.cancel_trigger(trade_position_id, request)

            # # ---------- NORMAL ORDER UPDATES ----------
            # if isinstance(request, UpdateNormalOrder):
            #     return ex.update_normal_order_request(trade_position_id, request)

            # # ---------- DISCRETIONARY REQUEST UPDATES ----------
            # if isinstance(request, UpdateDiscretionaryOrderRequest):
            #     return ex.update_discretionary_order_request(trade_position_id, request)




    # -----------------------------------------------------
    # 5. MARK FAILED ACTION
    # -----------------------------------------------------
