from repository.containers import AllDBContainer
from repository.base import UnitOfWork,DBManagerInterface

from broker.interface import BrokerInterface
from data_fetcher.market import MarketDataFetcher
from typing import List,Tuple
from models.domain import TradePosition,NormalOrder
from models.memory import DecisionRecord,PlaceNormalOrder,ActionRecord,CancelNormalOrder
from errors.errors import InternalCrashError
from constants.agent import DecisionStatus,ActionStatus
from core.execution_engine.action_dispatcher import ActionDispatcher
from dtos.persistence import UpdateActionRecordDTO,UpdateNormalOrderDTO
from core.time import Clock
from constants.order import OrderStatus
from dataclasses import asdict

from core.execution_engine.reservation_manager import ReservationManager

from typing import List, Tuple, Optional
from dataclasses import asdict

class CrashRecoveryService:
    def __init__(
        self, 
        broker: BrokerInterface, 
        db_manager: DBManagerInterface, 
        db: AllDBContainer,
        reservation_manager:ReservationManager,
        action_dispatcher: ActionDispatcher
    ):
        self.broker = broker
        self.db_manager = db_manager
        self.db = db
        self.action_dispatcher = action_dispatcher
        self.reservation_manager=reservation_manager

        """
    ->Changes with internal system are crash resistant
     and dont need recovery due to atomicity
    ->When communication or execution with external system during crash,
    can make internal system state ambiguous
    ->This is why we need crash recovery
        ->Decision,Action,Order,Trigger
        ->Dr request are internal so dont need recovery
        ->Decision->Action->order
        ->Trigger

    """

    def recover(self):
        """Main entry point for system-wide recovery."""
        with UnitOfWork(self.db_manager) as uow:
            trade_positions = self.db.trade_position.find_all_active(uow=uow)

            for tp in trade_positions:
                decisions = self.db.decision_record.find_all_active_by_trade_position_id(
                    trade_position_id=tp.id, 
                    uow=uow
                )
                
                for decision in decisions:
                    # Security check: Session mismatch indicates a major state drift
                    if decision.session_id != tp.session_id:
                        raise InternalCrashError("Recovery", f"Session mismatch on Decision {decision.id}")
                    
                    if decision.status in (DecisionStatus.INPROGRESS, DecisionStatus.PENDING):
                        if decision.status == DecisionStatus.INPROGRESS:
                            self.recover_decision(decision_id=decision.id, uow=uow)
                        
                        # Once ambiguous actions are cleaned, resume normal execution
                        self.action_dispatcher.execute_actions(decision_id=decision.id)

    def recover_decision(self, decision_id: int, uow: UnitOfWork):
        """Finds and resolves INPROGRESS actions within a decision."""
        actions = self.db.action_record.find_all_by_decision_id(
            decision_id=decision_id, 
            order_by="execution_order", 
            uow=uow
        )

        for action in actions:
            if action.status == ActionStatus.INPROGRESS:
                self.recover_action(action=action, uow=uow)
                # Since actions are sequential, we stop after resolving the 'stuck' one
                return

    def recover_action(self, action: ActionRecord, uow: UnitOfWork):
        """Determines external truth and moves action to SUCCESS or PENDING."""
        action=self.db.action_record.get_by_id_for_update(id=action.id,uow=uow)

        if action.status!=ActionStatus.INPROGRESS:
            return

        request = action.request
        post_state = None
        is_success = False

        # Route based on Request Type
        if isinstance(request, PlaceNormalOrder):
            post_state, is_success = self._recover_place_normal_order(action, uow)
        elif isinstance(request, CancelNormalOrder):
            post_state, is_success = self._recover_cancel_normal_order(action, uow)
        # Add other types (OCO, etc.) here

        if is_success:
            action_status=ActionStatus.SUCCESS
        else:
            action_status=ActionStatus.FAILURE
        
            # External action confirmed; finalize internal record

        post_state = asdict(post_state) if post_state else None
    
        action.transition.post_state=post_state
        self.db.action_record.update_by_id(
            id=action.id,
            data=UpdateActionRecordDTO(
                status=action_status,
                transition=action.transition,
                completed_at=Clock.now()
            ),
            uow=uow
        )


    def _recover_place_normal_order(self, action: ActionRecord, uow: UnitOfWork) -> Tuple[Optional[NormalOrder], bool]:
        order = self.db.normal_order.find_active_by_last_action_id(last_action_id=action.id, uow=uow)

        if order is None :
            return None, False
        
        order=self.db.normal_order.get_by_id_for_update(id=order.id,uow=uow)

        if order.status != OrderStatus.PLACEMENT_REQUESTED:
            return order, True
        # Check if the Broker actually received it using Client UID
        real_order = self.broker.get_order_info_by_client_order_id(client_order_id=order.client_order_id)
        
        if real_order is None:
            self.db.normal_order.update_by_id(
                id=order.id,
                data=UpdateNormalOrderDTO(
                    status=OrderStatus.REJECTED,
                    error_msg="Crash Recovery"
                ),
                uow=uow
            )
            self.reservation_manager.unlock_capital(
                capital=order.allocated_capital,
                trade_position_id=order.trade_position_id,
                uow=uow
            )
            return order, False # Broker never saw it
        
        # Success: Update internal order state to match broker
        self.db.normal_order.update_by_id(
            id=order.id,
            data=UpdateNormalOrderDTO(
                broker_transaction_id=real_order.order_id,
                status=OrderStatus.PENDING
            ),
            uow=uow
        )
        self.reservation_manager.commit_capital(
                capital=order.allocated_capital,
                trade_position_id=order.trade_position_id,
                uow=uow
            )
        
        return self.db.normal_order.get_by_id(id=order.id, uow=uow), True

    def _recover_cancel_normal_order(self, action: ActionRecord, uow: UnitOfWork) -> Tuple[None, bool]:
        order = self.db.normal_order.find_active_by_last_action_id(last_action_id=action.id, uow=uow)

        if order is None:
            return None, False


        order=self.db.normal_order.get_by_id_for_update(id=order.id,uow=uow)
        
        if order.status != OrderStatus.CANCEL_REQUESTED:
            return None, False

        real_order = self.broker.get_order_info_by_id(order_id=order.broker_transaction_id)
        
        # Verify if cancellation actually completed externally
        if real_order is not None and real_order.status != OrderStatus.CANCELED:
            self.db.normal_order.update_by_id(
                id=order.id,
                data=UpdateNormalOrderDTO(
                    status=OrderStatus.PENDING
                ),
                uow=uow
            )
            return None, False
        

        self.db.normal_order.update_by_id(
            id=order.id,
            data=UpdateNormalOrderDTO(
                status=OrderStatus.CANCELED,
                completed_at=Clock.now(),
                completed_session_id=action.session_id
            ),
            uow=uow
        )
        return None, True

                






