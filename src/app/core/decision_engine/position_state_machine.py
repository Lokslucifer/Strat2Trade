from repository.containers import AllDBContainer
from repository.base import DBContext
from data_fetcher.market import MarketDataFetcher
from core.execution_engine.reservation_manager import ReservationManager
from constants.agent import TradePositionState,Intent
from models.domain import TradePosition,WatchItem,WatchList
from dto.persistence import UpdateTradePositionDTO
from models.memory import *
from core.execution_engine.action_dispatcher import ActionDispatcher

from errors.errors import *

from constants.raw_data import AVAILABLE_INDICATORS
from constants.agent import  TimeFrameLevel
from broker.interface import BrokerInterface
from models.llm_state import BaseAgentState
from core.decision_engine.state_builder import StateBuilder


from dataclasses import asdict


class PositionStateMachine:
    def __init__(
        self,
        db_context: DBContext,
        db: AllDBContainer,
        data_fetcher:MarketDataFetcher,
        reservation_manager:ReservationManager,
        action_dispatcher:ActionDispatcher,
        broker:BrokerInterface
    ):
        self.db=db
        self.db_context=db_context
        self.data_fetcher=data_fetcher
        self.reservation_manager=reservation_manager

        self.action_dispatcher=action_dispatcher

        self.entry_agent_workflow=None
        self.management_agent_workflow=None
        self.interpretor=None
        self.action_executor=None

        self.broker=broker

        self.state_mapper={}
        self.state_mapper[TradePositionState.START]=self.start_state
        self.state_mapper[TradePositionState.ENTRY]=self.entry_state

        self.state_builder=StateBuilder(db_context=db_context,db=db,data_fetcher=data_fetcher,broker=broker)

    
    def manage(self,trade_position_id:int):
        #acquire the lock
        #
        with self.db_context.transaction()  as cursor:
            trade_position=self.db.trade_position.get_trade_position_by_id(id=trade_position_id,cursor=cursor)
            if trade_position.state in self.state_mapper:
                return self.state_mapper[trade_position.state](trade_position)
            raise ValueError("Invalid state")

    def start_state(self,trade_position:TradePosition):

        with self.db_context.transaction() as cursor:
            self.reservation_manager.allocate_capital_size_for_entry(trade_position_id=trade_position.id,watch_list_id=trade_position.watch_list_id)
            self.db.trade_position.update_trade_position_by_id(id=trade_position.id,data=UpdateTradePositionDTO(state=TradePositionState.ENTRY),cursor=cursor)
        self.process(trade_position.id)

    def _reconcile_internal_state(self, trade_position: TradePosition):
        with self.db_context.transaction() as cursor:

            active_orders = self.db.normal_order \
                .find_all_active_orders_by_trade_position_id_for_update(
                    trade_position_id=trade_position.id,
                    cursor=cursor
                )

            active_triggers = self.db.trigger \
                .find_all_active_triggers_by_trade_position_id_for_update(
                    trade_position_id=trade_position.id,
                    cursor=cursor
                )

            active_dr_requests = self.db.discretionary_order_request \
                .find_all_active_discretionary_requests_by_trade_position_id_for_update(
                    trade_position_id=trade_position.id,
                    cursor=cursor
                )

            trigger_orders = [o for o in active_orders if o.intent == Intent.TRIGGER]
            normal_orders = [o for o in active_orders if o.intent != Intent.TRIGGER]

            # Enforce invariants
            if len(normal_orders) + len(active_dr_requests) > 1:
                raise InconsistentInternalStateError()

            if len(active_triggers) > 1:
                raise InconsistentInternalStateError()
            
            reconcile_action_ids=[]

            # Normalize: record cancellations ONLY
            for order in trigger_orders:
                decision_id = self.db.decision_record.create_decision(
                    DecisionRecord(
                        source=DecisionSource.SYSTEM,
                        decision_info=ExternalDecision(
                            reasoning=f"Cancel trigger-intent order {order.id}"
                        ),
                    ),
                    cursor=cursor
                )

                action_id=self.db.action_record.create_action(
                    ActionRecord(
                        trade_position_id=trade_position.id,
                        request=CancelNormalOrder(id=order.id),
                        decision_record_id=decision_id,
                        created_at=Clock.now(),
                        created_session_id=trade_position.session_id,
                    ),
                    cursor=cursor
                )
                reconcile_action_ids.append(action_id)
            return reconcile_action_ids

        




    def entry_state(self,trade_position:TradePosition):
        #Delete trigger order-done
        #validate the one order rule-done
        
        #Fetch past session changes
        #Fetch market changes

        #build state
        #run agent
        #interpret
        #execute
        #no need for all inside one transaction
        reconcile_action_ids=self._reconcile_internal_state(trade_position=trade_position)
        self.action_dispatcher.execute_actions(action_ids=reconcile_action_ids)

        input_state=self.state_builder.build_state_for_entry(trade_position=trade_position)

        output_state=self.entry_agent_workflow.invoke(input_state)

        if(not isinstance(output_state,BaseAgentState)):
            raise ValueError()
        
        output=output_state.output
        








 











        











        

