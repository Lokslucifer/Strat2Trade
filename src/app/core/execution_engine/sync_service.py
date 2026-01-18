

from repository.containers import AllDBContainer
from repository.base import DBContext
from core.time.custom_date_time.interface import CustomDateTime
from broker.interface import BrokerInterface
from data_fetcher.market import MarketDataFetcher
from dtos.persistence import UpdateTriggerDTO,UpdateNormalOrderDTO,UpdateActionRecordDTO,UpdateWatchListDTO,UpdateTradePositionDTO
from dtos.broker import TriggerInfoDTO,OrderInfoDTO,HoldingInfoDTO
from models.domain import NormalOrder,DiscretionaryOrderRequest,SyncPolicy,Trigger

from models.memory import *
from models.domain import TradePosition,WatchItem,WatchList
from constants.agent import Intent,DecisionSource
from constants.order import OrderStatus,Side
from constants.agent import TradePositionState

from errors.errors import NonCrashError,InconsistentInternalStateError,OrderAlreadyExecuted
import math

import copy
from core.utils import rupees_to_paise_floor,rupees_to_paise_ceil

from core.execution_engine.reservation_manager import ReservationManager

from dataclasses import asdict, is_dataclass

from config import CONFIG
from typing import Any

# """
# I need to track order fills,status changes
# I need to track the trigger fills,trigger status changes
# ->I have all the snapshot of the past pending order
# ->At present I fetch current snapshot and find the dif for past pending order
# ->What is not tracked->recently added orders
# ->there fore i will add the created orders to pending order snapshot
# """


def combine_pnl_pct(pct1, pnl1, pct2, pnl2) -> float:
    """
    Combine two realized PnL segments:
    - pct1, pnl1 : first segment (percent + amount)
    - pct2, pnl2 : second segment

    Returns:
        New effective percent return across both segments.
    """

    pct1 = float(pct1 or 0.0)
    pnl1 = float(pnl1 or 0.0)
    pct2 = float(pct2 or 0.0)
    pnl2 = float(pnl2 or 0.0)

    def invested(pct, pnl):
        if pct == 0.0:
            return 0.0
        return pnl / (pct / 100.0)

    invested1 = invested(pct1, pnl1)
    invested2 = invested(pct2, pnl2)

    total_invested = invested1 + invested2
    total_pnl = pnl1 + pnl2

    if total_invested == 0:
        # fallback: if only pct2 is valid, return pct2, else pct1
        return round(pct2 if pct2 != 0.0 else pct1, 2)

    return round((total_pnl / total_invested) * 100.0, 2)

def is_active(order:Union[OrderInfoDTO,TriggerInfoDTO]):
    if(order.status in(OrderStatus.TRANSIT,OrderStatus.PENDING,OrderStatus.PARTIAL_FILLED)):
        return True
    return False

class SyncService:
    def __init__(self, broker: BrokerInterface, db_context: DBContext, db: AllDBContainer,reservation_manager:ReservationManager):
        self.broker = broker
        self.db_context = db_context
        self.db = db
        self.reservation_manager=reservation_manager
    
        
        # Apply sync policy
        self.sync_policy = SyncPolicy(**CONFIG['sync_policy'])


    def sync_trigger_manual_revertable_changes(
        self,
        trade_position: TradePosition,
        trigger: Trigger,
        real_trigger: Optional[TriggerInfoDTO],
        cursor: Any
    ):
        if real_trigger is None:
            return

        # Detect external modification of TP/SL
        human_changed = (
            real_trigger.stop_loss != trigger.stop_loss
            or real_trigger.take_profit != trigger.take_profit
            or (real_trigger.status==OrderStatus.CANCELED and trigger.status!=OrderStatus.CANCEL_REQUESTED)
        )
        
        if not human_changed:
            return

        # -------------------------
        # Log human modification
        # -------------------------
        human_decision = ExternalDecision(reasoning="Human manually modified trigger SL/TP")

        human_decision_record = DecisionRecord(
            source=DecisionSource.HUMAN, decision_info=human_decision
        )

        human_record_id = self.db.decision_record.create_decision(
            decision_record=human_decision_record, cursor=cursor
        )

        # Build PRE & POST snapshots
        pre_state = copy.deepcopy(trigger)
        post_state = copy.deepcopy(trigger)
        post_state.stop_loss = real_trigger.stop_loss
        post_state.take_profit = real_trigger.take_profit

        transition = TransitionSnapshot(pre_state=pre_state, post_state=post_state)

        # Log the modification in local action log
        action = ActionRecord(
            trade_position_id=trade_position.id,
       
            request=UpdateTrigger(
                id=trigger.id,
                stop_loss=real_trigger.stop_loss,
                take_profit=real_trigger.take_profit,
            ),
            status=ActionStatus.SUCCESS,
            transition=transition,
            decision_record_id=human_record_id,
            created_at=Clock.now(),
            created_session_id=trade_position.session_id,
            completed_at=Clock.now(),
            completed_session_id=trade_position.session_id
        )
        self.db.action_record.create_action(action_record=action, cursor=cursor)

        # Update local DB with human change
        self.db.trigger.update_trigger_by_id(
            id=trigger.id,
            data=UpdateTriggerDTO(
                stop_loss=real_trigger.stop_loss,
                take_profit=real_trigger.take_profit
            ),
            cursor=cursor
        )

        # If human override allowed OR order already executed → accept change
        if self.sync_policy.human_override_enabled or trigger.status==OrderStatus.CANCELED:
            return

        # -------------------------
        # Revert human modification
        # -------------------------
        revert_decision = ExternalDecision(reasoning="System reverted manual modification")
        revert_record = DecisionRecord(
            source=DecisionSource.SYSTEM,
            decision_info=revert_decision
        )
        revert_record_id = self.db.decision_record.create_decision(
            decision_record=revert_record, cursor=cursor
        )

        # PRE = human modified state, POST = system original state
        pre_state = copy.deepcopy(post_state)
        post_state = copy.deepcopy(trigger)

        transition = TransitionSnapshot(pre_state=pre_state, post_state=post_state)

        # Log system revert action
        revert_action = ActionRecord(
            trade_position_id=trade_position.id,
          
            request=UpdateTrigger(
                id=trigger.id,
                stop_loss=trigger.stop_loss,
                take_profit=trigger.take_profit
            ),
            decision_record_id=revert_record_id,

            created_at=Clock.now(),
            created_session_id=trade_position.session_id,

        )
        revert_action_id = self.db.action_record.create_action(
            revert_action, cursor=cursor
        )

        # Apply revert on broker
        try:
            if not is_active(real_trigger.status):
                raise OrderAlreadyExecuted(
                    "Sync Service",
                    "Cannot revert: trigger already executed."
                )

            self.broker.modify_trigger_by_id(
                trigger_id=trigger.broker_transaction_id,
                stop_loss=trigger.stop_loss,
                take_profit=trigger.take_profit
            )

            # Update DB with reverted values
            self.db.trigger.update_trigger_by_id(
                id=trigger.id,
                data=UpdateTriggerDTO(
                    stop_loss=trigger.stop_loss,
                    take_profit=trigger.take_profit
                ),
                cursor=cursor
            )


            self.db.action_record.update_action_by_id(
                id=revert_action_id,
                data=UpdateActionRecordDTO(status=ActionStatus.SUCCESS, transition=transition,completed_at=Clock.now(),completed_session_id=trade_position.session_id),
                cursor=cursor
            )

        except NonCrashError as e:
            self.db.action_record.update_action_by_id(
                id=revert_action_id,
                data=UpdateActionRecordDTO(status=ActionStatus.FAILURE, error_msg=e,completed_at=Clock.now(),completed_session_id=trade_position.session_id),
                cursor=cursor
            )
            return
        
    def sync_trigger_manual_non_revertable_changes(
        self,
        trade_position: TradePosition,
        trigger: Trigger,
        real_trigger: Optional[TriggerInfoDTO],
        cursor: Any
    ):
        if real_trigger is None:
            return

        # Detect external modification of Orderstatus(Cancellation from human side)
        human_changed = (
        
            (real_trigger.status==OrderStatus.CANCELED and trigger.status!=OrderStatus.CANCEL_REQUESTED)
        )
        if not human_changed:
            return

        # -------------------------
        # Log human modification
        # -------------------------
        human_decision = ExternalDecision(reasoning="Human manually cancelled trigger SL/TP")
        human_decision_record = DecisionRecord(
            source=DecisionSource.HUMAN, decision_info=human_decision
        )
        human_record_id = self.db.decision_record.create_decision(
            decision_record=human_decision_record, cursor=cursor
        )

        # Build PRE & POST snapshots
        pre_state = copy.deepcopy(trigger)
        post_state = None

        transition = TransitionSnapshot(pre_state=pre_state, post_state=post_state)

        # Log the modification in local action log
        action = ActionRecord(
            trade_position_id=trade_position.id,
         
            request=CancelTrigger(
                id=trigger.id,
            ),
            status=ActionStatus.SUCCESS,
            transition=transition,
            decision_record_id=human_record_id,
            created_at=Clock.now(),
            created_session_id=trade_position.session_id,
            completed_at=Clock.now(),
            completed_session_id=trade_position.session_id
        )
        self.db.action_record.create_action(action_record=action, cursor=cursor)

        # Update local DB with human change
        self.db.trigger.update_trigger_by_id(
            id=trigger.id,
            data=UpdateTriggerDTO(
                status=OrderStatus.CANCELED,
                completed_at=Clock.now(),
                completed_session_id=trade_position.session_id
            ),
            cursor=cursor
        )

        
    def sync_trigger_execution(
        self,
        trade_position: TradePosition,
        trigger: Trigger,
        real_trigger: Optional[TriggerInfoDTO],
        cursor: Any,
    ):
        # -------------------------
        # Validate trigger fired
        # -------------------------
        if real_trigger is None:
            return

        if real_trigger.status != OrderStatus.EXECUTED:
            return

        if real_trigger.order_id is None:
            return

        # Fetch the actual order from broker
        broker_order = self.broker.get_order_info_by_id(
            order_id=real_trigger.order_id
        )

        # -------------------------
        # Create local order record
        # -------------------------
        local_order = NormalOrder(
            trade_position_id=trade_position.id,
            broker_transaction_id=real_trigger.order_id,
            side=broker_order.side,
            quantity=broker_order.quantity,
            order_type=broker_order.order_type,
            intent=Intent.TRIGGER,
            limit_price=broker_order.limit_price,
            stop_price=broker_order.stop_price,
            created_session_id=trade_position.session_id,
        )

        self.db.normal_order.create_normal_order(
            order=local_order,
            cursor=cursor,
        )

        # -------------------------
        # Create SYSTEM decision record
        # -------------------------
        system_trigger_decision = ExternalDecision(
            reasoning=f"System placed order due to trigger: {trigger}"
        )

        system_trigger_decision_record = DecisionRecord(
            source=DecisionSource.SYSTEM,
            decision_info=system_trigger_decision,
        )

        decision_record_id = self.db.decision_record.create_decision(
            decision_record=system_trigger_decision_record,
            cursor=cursor,
        )

        # -------------------------
        # Transition snapshot
        # -------------------------
        transition_snapshot = TransitionSnapshot(
            pre_state=None,
            post_state=copy.deepcopy(local_order),
        )

        # -------------------------
        # Create the ActionRecord
        # -------------------------
        trigger_action_record = ActionRecord(
            trade_position_id=trade_position.id,
            request=PlaceNormalOrder(
                side=broker_order.side,
                order_type=broker_order.order_type,
                intent=Intent.TRIGGER,
                limit_price=broker_order.limit_price,
                stop_price=broker_order.stop_price,
            ),
            decision_record_id=decision_record_id,
            transition=transition_snapshot,
            created_session_id=trade_position.session_id,
            created_at=Clock.now(),
            completed_at=Clock.now(),
            completed_session_id=trade_position.session_id
        )

        self.db.action_record.create_action(
            trigger_action_record,
            cursor=cursor,
        )


    def sync_trigger_with_holding(
        self,
        trade_position:TradePosition,
        watch_item: WatchItem,
        trigger: Trigger,
        real_trigger: Optional[TriggerInfoDTO],
        holding_info: Optional[HoldingInfoDTO],
        cursor: Any,
    ):

        # No holdings → no trigger needed
        if holding_info is None or holding_info.quantity == 0:
            return


        # ----------------------
        # CASE 1: No trigger exists OR broker says trigger is dead → recreate
        # ----------------------
        if real_trigger is None:

            response = self.broker.place_trigger(
                symbol=watch_item.symbol,
                exchange=watch_item.exchange,
                segment=watch_item.segment,
                quantity=holding_info.quantity,
                side=trigger.side,
                stop_loss=trigger.stop_loss,
                take_profit=trigger.take_profit,
            )

            self.db.trigger.update_trigger_by_id(
                id=trigger.id,
                data=UpdateTriggerDTO(broker_transaction_id=response.id),
                cursor=cursor,
            )

            return
        
        if not is_active(real_trigger):
            response = self.broker.place_trigger(
                symbol=watch_item.symbol,
                exchange=watch_item.exchange,
                segment=watch_item.segment,
                quantity=holding_info.quantity,
                side=trigger.side,
                stop_loss=trigger.stop_loss,
                take_profit=trigger.take_profit,
            )

            self.db.trigger.create_trigger(
                trigger=Trigger(trade_position_id=trade_position.id,
                                 stop_loss=trigger.stop_loss,
                                 take_profit=trigger.take_profit,
                                 broker_transaction_id=response.id,
                                 created_session_id=trade_position.session_id),

                cursor=cursor,
            )

            return


        # ----------------------
        # CASE 2: Trigger exists but quantity mismatched → modify trigger
        # ----------------------
        if real_trigger.quantity != holding_info.quantity:

            self.broker.modify_trigger_by_id(
                trigger_id=trigger.broker_transaction_id,
                quantity=holding_info.quantity,
            )

            return


    def sync_trigger_pipeline(self, trade_position:TradePosition,watch_item:WatchItem,cursor:Any):

        with self.db_context.transaction() as cursor:


            triggers = self.db.trigger.find_all_active_triggers_by_trade_position_id_for_update(
                trade_position_id=trade_position.id,
                cursor=cursor
            )

            for trigger in triggers:

                holding_info = self.broker.get_holdings_info_by_symbol_segment_exchange(
                    symbol=watch_item.symbol,
                    segment=watch_item.segment,
                    exchange=watch_item.exchange
                )


                real_trigger = None
                if trigger.broker_transaction_id is not None:
                    real_trigger = self.broker.get_trigger_info_by_id(
                        trigger_id=trigger.broker_transaction_id
                    )

                # Order: detect human change → place new trigger → sync quantity
                #This should happen periodically
                #Checked
                self.sync_trigger_manual_revertable_changes(
                    trade_position=trade_position,
                    trigger=trigger,
                    real_trigger=real_trigger,
                    cursor=cursor
                )

                self.sync_trigger_manual_non_revertable_changes(
                    trade_position=trade_position,
                    trigger=trigger,
                    real_trigger=real_trigger,
                    cursor=cursor
                )

                # update trigger status in db FIRST
                self.db.trigger.update_trigger_by_id(
                    id=trigger.id,
                    data=UpdateNormalOrderDTO(
                        status=real_trigger.status,
                    ),
                    cursor=cursor
                )

                self.sync_trigger_execution(
                    trade_position=trade_position,
                    trigger=trigger,
                    real_trigger=real_trigger,
                    cursor=cursor
                )

                #If trigger cancelled or not placed, should be placed
                #This also happen periodically
                self.sync_trigger_with_holding(
                    trade_position=trade_position,
                    watch_item=watch_item,
                    trigger=trigger,
                    real_trigger=real_trigger,
                    holding_info=holding_info,
                    cursor=cursor
                )



    def sync_order_manual_revertable_changes(self, trade_position_id: int,session_id:int, order: NormalOrder, real_order: OrderInfoDTO, cursor: Any):

        if (
            order.order_type == real_order.order_type
            and order.limit_price == real_order.limit_price
            and order.stop_price == real_order.stop_price
            and order.quantity == real_order.quantity
        ):
            return

        # ---- Log human action ----
        human_decision = ExternalDecision(reasoning="Human manually modified Order")
        human_decision_record = DecisionRecord(
            source=DecisionSource.HUMAN,
            decision_info=human_decision
        )
        human_record_id = self.db.decision_record.create_decision(
            record=human_decision_record, cursor=cursor
        )

        # PRE & POST snapshots
        pre_state = copy.deepcopy(order)
        post_state = copy.deepcopy(order)
        post_state.order_type = real_order.order_type
        post_state.limit_price = real_order.limit_price
        post_state.stop_price = real_order.stop_price
        post_state.quantity = real_order.quantity

        transition = TransitionSnapshot(pre_state=pre_state, post_state=post_state)

        # Log action
        action = ActionRecord(
            trade_position_id=trade_position_id,
            request=UpdateNormalOrder(
                id=order.id,
                order_type=real_order.order_type,
                limit_price=real_order.limit_price,
                stop_price=real_order.stop_price,
                quantity=real_order.quantity
            ),
            status=ActionStatus.SUCCESS,
            transition=transition,
            decision_record_id=human_record_id,
            created_at=Clock.now(),
            created_session_id=session_id,
            completed_at=Clock.now(),
            completed_session_id=session_id
        )
        self.db.action_record.create_action(action, cursor=cursor)

        # Update local DB
        self.db.normal_order.update_normal_order_by_id(
            id=order.id,
            data=UpdateNormalOrderDTO(
                order_type=real_order.order_type,
                limit_price=real_order.limit_price,
                stop_price=real_order.stop_price,
                quantity=real_order.quantity
            ),
            cursor=cursor
        )

        # Accept human edit
        if self.sync_policy.human_override_enabled:
            return

        # ---- Revert human modification ----
        revert_decision = ExternalDecision(reasoning="System reverted manual modification")
        revert_record = DecisionRecord(
            source=DecisionSource.SYSTEM,
            decision_info=revert_decision
        )
        revert_record_id = self.db.decision_record.create_decision(
            record=revert_record, cursor=cursor
        )

        # human-modified PRE, system POST
        pre_state = copy.deepcopy(post_state)
        post_state = copy.deepcopy(order)

        transition = TransitionSnapshot(pre_state=pre_state, post_state=post_state)

        action = ActionRecord(
            trade_position_id=trade_position_id,
            request=UpdateNormalOrder(
                id=order.id,
                order_type=order.order_type,
                limit_price=order.limit_price,
                stop_price=order.stop_price,
                quantity=order.quantity
            ),
            decision_record_id=revert_record_id,

            created_at=Clock.now(),
            created_session_id=session_id,

        )
        action_id = self.db.action_record.create_action(action, cursor=cursor)

        try:
            if real_order.status != OrderStatus.PENDING:
                raise OrderAlreadyExecuted(
                    "Sync Service",
                    "Cannot revert order: it is already executed."
                )

            self.broker.modify_order_by_id(
                order_id=order.broker_transaction_id,
                quantity=order.quantity,
                order_type=order.order_type,
                limit_price=order.limit_price,
                stop_price=order.stop_price
            )


            # revert local DB to system values
            self.db.normal_order.update_normal_order_by_id(
                id=order.id,
                data=UpdateNormalOrderDTO(
                    quantity=order.quantity,
                    order_type=order.order_type,
                    limit_price=order.limit_price,
                    stop_price=order.stop_price
                ),
                cursor=cursor
            )

            self.db.action_record.update_action_by_id(
                id=action_id,
                data=UpdateActionRecordDTO(status=ActionStatus.SUCCESS, transition=transition,completed_at=Clock.now(),completed_session_id=session_id),
                cursor=cursor
            )

        except NonCrashError as e:
            self.db.action_record.update_action_by_id(
                id=action_id,
                data=UpdateActionRecordDTO(status=ActionStatus.FAILURE, error_msg=str(e),completed_at=Clock.now(),completed_session_id=session_id),
                cursor=cursor
            )
            return


    def sync_order_manual_non_revertable_changes(self, trade_position:TradePosition, order: NormalOrder, real_order: OrderInfoDTO, cursor: Any):

        human_changed = (
        
            (real_order.status==OrderStatus.CANCELED and order.status!=OrderStatus.CANCEL_REQUESTED)
        )

        if not human_changed:
            return
    

        # ---- Log human action ----
        human_decision = ExternalDecision(reasoning="Human manually Cancelled Order")
        human_decision_record = DecisionRecord(
            source=DecisionSource.HUMAN,
            decision_info=human_decision
        )
        human_record_id = self.db.decision_record.create_decision(
            record=human_decision_record, cursor=cursor
        )

        # PRE & POST snapshots
        pre_state = copy.deepcopy(order)
        post_state = None

        transition = TransitionSnapshot(pre_state=pre_state, post_state=post_state)

        # Log action
        action = ActionRecord(
            trade_position_id=trade_position.id,
            request=CancelNormalOrder(
                id=order.id,
            ),
            status=ActionStatus.SUCCESS,
            transition=transition,
            decision_record_id=human_record_id,
            created_at=Clock.now(),
            created_session_id=trade_position.session_id,
            completed_at=Clock.now(),
            completed_session_id=trade_position.session_id
        )
        self.db.action_record.create_action(action, cursor=cursor)

        # Update local DB
        self.db.normal_order.update_normal_order_by_id(
            id=order.id,
            data=UpdateNormalOrderDTO(
                status=OrderStatus.CANCELED,
                completed_at=Clock.now(),
                completed_session_id=trade_position.session_id

            ),
            cursor=cursor
        )

       

    def sync_order_entry_price(self, trade_position: TradePosition, watch_item: WatchItem,
                           order: NormalOrder, real_order: OrderInfoDTO, cursor: Any):
        """
        Syncing the final traded price with trade position entry price

        """

        if order.side != Side.BUY:
            return

        fill_qty = real_order.quantity - real_order.remaining_quantity
        fill_price = float(real_order.avg_traded_price)

        holding_info = self.broker.get_holdings_info_by_symbol_segment_exchange(
            symbol=watch_item.symbol,
            segment=watch_item.segment,
            exchange=watch_item.exchange
        )

        holding_qty = holding_info.quantity if holding_info is not None else 0

        denom = holding_qty + fill_qty
        if denom > 0:
            trade_position.avg_entry_price = (
                (float(trade_position.avg_entry_price or 0.0) * holding_qty)
                + (fill_price * fill_qty)
            ) / denom

        self.db.trade_position.update_trade_position_by_id(
            id=trade_position.id,
            data=UpdateTradePositionDTO(avg_entry_price=trade_position.avg_entry_price),
            cursor=cursor
        )


    def sync_order_realized_pnl(self, trade_position: TradePosition, watch_list: WatchList,
                            order: NormalOrder, real_order: OrderInfoDTO, cursor: Any):
        
        if order.side != Side.SELL:
            return

        fill_qty = real_order.quantity - real_order.remaining_quantity
        fill_price = float(real_order.avg_traded_price)
        entry_price = trade_position.avg_entry_price

        if entry_price is None or entry_price <= 0:
            raise InconsistentInternalStateError(
                "Sync Service",
                f"Average Entry Price missing or invalid for a SELL execution. TradePosition: {trade_position}"
            )

        pnl = (fill_price - entry_price) * fill_qty
        pct = round((fill_price - entry_price) * 100.0 / entry_price, 2)


        trade_position.realized_pnl = (trade_position.realized_pnl or 0.0) + pnl
        trade_position.realized_pct = combine_pnl_pct(
            pct1=(trade_position.realized_pct or 0.0),
            pnl1=(trade_position.realized_pnl or 0.0),
            pct2=pct,
            pnl2=pnl
        )

        watch_list.realized_pnl = (watch_list.realized_pnl or 0.0) + pnl
        watch_list.realized_pct = combine_pnl_pct(
            pct1=(watch_list.realized_pct or 0.0),
            pnl1=(watch_list.realized_pnl or 0.0),
            pct2=pct,
            pnl2=pnl
        )

        # persist
        self.db.watch_list.update_watch_list_by_id_for_update(
            id=watch_list.id,
            data=UpdateWatchListDTO(
                realized_pnl=watch_list.realized_pnl,
                realized_pct=watch_list.realized_pct
            ),
            cursor=cursor
        )

        self.db.trade_position.update_trade_position_by_id(
            id=trade_position.id,
            data=UpdateTradePositionDTO(
                realized_pnl=trade_position.realized_pnl,
                realized_pct=trade_position.realized_pct
            ),
            cursor=cursor
        )

        self.db.normal_order.update_normal_order_by_id(
            id=order.id,
            data=UpdateNormalOrderDTO(
                realized_pnl=pnl,
                realized_pct=pct
            ),
            cursor=cursor
        )


    def sync_order_inventory_adjustments(self, trade_position: TradePosition, watch_list: WatchList,
                                     order: NormalOrder, real_order: OrderInfoDTO, cursor: Any):
            
            #Even One filled is consider it purposed is finised
            #Let us say, a enter order is placed, it is partial filled,remaining order is cancelled
            #Now the remaining fund allocated for entry is not being utilised
            #If entry order is fully executed it, it indicates no remaining fund for entry.
            #So agent cant place new entry order, if order is partiall, agent should be
            #allowed to place the new entry order on remaining fund,it is similar
            #to order modification, but order is expired

            fill_qty = real_order.quantity - real_order.remaining_quantity

            remaining_qty=real_order.remaining_quantity

            # SELL SIDE LOGIC
            if real_order.side == Side.SELL:

                total_qty = trade_position.add_on_total_quantity
                release_qty = min(total_qty, fill_qty)

                if release_qty!=total_qty:

                    if total_qty > 0:
                        pct = max(0.0, min(round(release_qty / total_qty, 4), 1.0))
                        remaining = round((1 - pct) * trade_position.add_on_count, 2)

                        release_count = (
                            math.ceil(trade_position.add_on_count) -
                            math.ceil(remaining)
                        )

                        trade_position.add_on_count = remaining
                        trade_position.add_on_total_quantity -= release_qty

                        watch_list.addon_positions_filled -= release_count

                else:
                    release_count = int(math.ceil(trade_position.add_on_count))
                    watch_list.addon_positions_filled -= release_count
                    trade_position.add_on_count = 0.0
                    trade_position.add_on_total_quantity = 0

            # BUY SIDE LOGIC
            else:
                remaining_capital=order.capital_allocated-rupees_to_paise_ceil(real_order.avg_traded_price*fill_qty)

                if(remaining_capital<0):
                    remaining_capital=0

                if trade_position.state==TradePositionState.MANAGEMENT:
                    trade_position.add_on_total_quantity += fill_qty

                if real_order.status!=OrderStatus.EXECUTED:
                    self.reservation_manager.release_capital(capital=remaining_capital,trade_position_id=trade_position.id,cursor=cursor)
                else:
                    self.reservation_manager.free_reservation(trade_position_id=trade_position.id,cursor=cursor)


            # Validate
            if trade_position.add_on_total_quantity < 0 or trade_position.add_on_count < -1e-6:
                raise InconsistentInternalStateError("Sync Service",
                    f"inconsistent state for trade position: {trade_position}")

            self.db.trade_position.update_trade_position_by_id(
                id=trade_position.id,
                data=UpdateTradePositionDTO(
                    add_on_count=trade_position.add_on_count,
                    add_on_total_quantity=trade_position.add_on_total_quantity
                ),
                cursor=cursor
            )


    def sync_orders_pipeline(self, trade_position: TradePosition,watch_item:WatchItem,watch_list:WatchList,cursor:Any):




        live_orders = self.db.normal_order.find_all_active_orders_by_trade_position_id_for_update(
            trade_position_id=trade_position.id, cursor=cursor
        )
        #live orders are order with statuses (pending,paritially ,transist)


        for order in live_orders:

            #Order is full cancelled or executed(No changes could have happened)


            real_order = self.broker.get_order_info_by_id(
                order_id=order.broker_transaction_id
            )

            # handle human modifications
            #Need periodically
            #Checked
            self.sync_order_manual_revertable_changes(
                trade_position_id=trade_position.id,
                order=order,
                real_order=real_order,
                cursor=cursor
            )

            self.sync_order_manual_non_revertable_changes(
                trade_position_id=trade_position.id,
                order=order,
                real_order=real_order,
                cursor=cursor
            )

            
            # update order status in db FIRST
            self.db.normal_order.update_normal_order_by_id(
                id=order.id,
                data=UpdateNormalOrderDTO(
                    status=real_order.status,
                    avg_traded_price=real_order.avg_traded_price
                ),
                cursor=cursor
            )

            #if the order is live, not need to change anything
            if(is_active(real_order)):
                continue


            #If order is reached its final state,

            #then the price is synced with trade position avg entry price
            self.sync_order_entry_price(
                trade_position=trade_position,
                watch_item=watch_item,
                order=order,
                real_order=real_order,
                cursor=cursor
            )

            #then the realised pnl is calculated

            self.sync_order_realized_pnl(
                trade_position=trade_position,
                watch_list=watch_list,
                order=order,
                real_order=real_order,
                cursor=cursor
            )

            #Then the order inventory is adjusted
            self.sync_order_inventory_adjustments(
                trade_position=trade_position,
                watch_list=watch_list,
                order=order,
                real_order=real_order,
                cursor=cursor
            )



    def sync_trade_position(self,trade_position_id:int):
        
        with self.db_context.transaction() as cursor:

            trade_position = self.db.trade_position.get_trade_position_by_id_for_update(
                id=trade_position_id, cursor=cursor
            )

            watch_item = self.db.watch_item.get_watch_item_by_id(
                id=trade_position.watch_item_id, cursor=cursor
            )

            watch_list = self.db.watch_list.get_watch_list_by_id_for_update(
                id=trade_position.watch_list_id, cursor=cursor
            )

            self.sync_trigger_pipeline(trade_position=trade_position,
                                        watch_item=watch_item,
                                        cursor=cursor)

            self.sync_orders_pipeline(trade_position=trade_position,
                                        watch_item=watch_item,
                                        watch_list=watch_list,
                                        cursor=cursor)
            
            

