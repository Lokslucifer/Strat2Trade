from repository.containers import AllDBContainer
from repository.base import UnitOfWork,DBManagerInterface

from broker.interface import BrokerInterface
from data_fetcher.market import MarketDataFetcher
from core.execution_engine.reservation_manager import ReservationManager
from models.domain import NormalOrder,TradePosition,OCOTrigger,WatchList
from dtos.broker import BrokerOrderInfo
from dtos.persistence import UpdateNormalOrderDTO,UpdateTradePositionDTO
from typing import Optional,Tuple
from models.domain import  InterventionPolicy
from models.memory import *
from constants.market import ExposureSide
from config import CONFIG
from constants.order import OrderStatus
import copy
from dataclasses import asdict
from utils import apply_floor_policy,apply_ceil_policy
import math

from errors.errors import InconsistentInternalStateError


def is_active(status:OrderStatus)->bool:
    if status in (OrderStatus.PENDING,OrderStatus.PARTIAL_FILLED):
        return True
    return False

def combine_pnl_pct(pct1:float, pnl1:int, pct2:float, pnl2:int) -> Tuple[int,float]:
    """
    Combine two realized PnL segments:
    - pct1, pnl1 : first segment (percent + amount)
    - pct2, pnl2 : second segment

    Returns:
        New effective percent return across both segments.
    """

    pct1 = float(pct1 or 0.0)
    pnl1 = int(pnl1 or 0)
    pct2 = float(pct2 or 0.0)
    pnl2 = int(pnl2 or 0)

    def invested(pct, pnl):
        if pct == 0.0:
            return 0.0
        return apply_floor_policy(pnl / (pct / 100.0))

    invested1 = invested(pct1, pnl1)
    invested2 = invested(pct2, pnl2)

    total_invested = invested1 + invested2
    total_pnl = pnl1 + pnl2

    if total_invested == 0:
        # fallback: if only pct2 is valid, return pct2, else pct1
        return pnl1+pnl2, round(pct2 if pct2 != 0.0 else pct1, 2)
    return pnl1+pnl2, round((total_pnl / total_invested) * 100.0, 2)


class ReconcilationService:
    def __init__(self, broker: BrokerInterface, data_fetcher:MarketDataFetcher,db_manager: DBManagerInterface, db: AllDBContainer,reservation_manager:ReservationManager):
        self.broker = broker
        self.db_manager=db_manager
        self.db = db
        self.reservation_manager=reservation_manager
        self.data_fetcher=data_fetcher
        self.intervention_policy = InterventionPolicy(CONFIG(**CONFIG['reconcilation']['intervention_policy']))
    
    """
    What is Reconcilation:
        ->Internal system is synced with external system
    What are externals we store internally:
        ->Order
        ->TradePosition
        ->Trigger
    Order:
        ->unknown Human changes need to be notes in internal state
        ->Revert the unknown human changes
        ->If Order reaches the endpoint, 
            ->reconcile it with
            internal system 
                ->trade position( entry price,realised pnl),
                ->Inventory(order limit and reservation)
    
    Trigger:
        ->Trigger quantity is periodically synced with holding
        ->unknown Human changes need to be notes in internal state
        ->Revert the unknown human changes
        ->If Trigger reaches the endpoint, reconcile it with
            internal system such as find and add trigger order
    """
    def reconcile_trade_position(self,trade_position_id:int):
        with UnitOfWork(self.db_manager) as uow:
            trade_position=self.db.trade_position.get_by_id_for_update(id=trade_position_id,uow=uow)
            self._reconcile_triggers()
            self._reconcile_orders()
            self._cancel_trigger_order()
    def record_and_sync_changes(self,trade_position_id:int,uow:UnitOfWork):
        """
            Human changes:
                Order:
                    ->Order params:order type,quantity,limit,stop price
                    ->Order status:Live->Cancel
                Trigger:
                    ->Trigger params:stop  loss,take profit
                    ->Trigger Status:Live->Cancel

            Broker Changes:
                Order:
                    ->Order status:Live->Order Status.Executed,Expired
                OCOTrigger:
                    ->OCOTrigger Status->Live->Executed(New EXIT order Placement)
            -Identification:
                ->Prepare External Context
            ->Position State machine
                ->Should manage a single trade position
                or 
            -Management:
                ->lock
                {
                ->Stop Dr executioner
                    ->No more  dr decision and execution
                ->Record changes
                    ->Human,broker changes
                ->Cancel Trigger order
                    ->Cancel exit order placed by trigger
                    ->This tells no need for order, i am there
                        i will take the control
                    ->Trigger  is needed when i am not there
                ->Validate Domain constraint
                    ->Sum of active order/dr request<=1
                    ->Sum of active triggers<=1

                ->Prepare Internal context
                }->Syncing
          
                ->release
                ->Prepare External Context
            

        """
    def _record_and_sync_human_changes(self):
        pass


    def _close_out_order(self,order_id:int,uow:UnitOfWork):

        order=self.db.normal_order.get_by_id_for_update(id=order_id,uow=uow)
        real_order=self.broker.get_order_info_by_id(order_id=order.broker_transaction_id)

        if real_order is not None and not is_active(real_order.status) and is_active(order.status):
            return
        
        trade_position=self.db.trade_position.get_by_id_for_update(id=order.trade_position_id,uow=uow)
        watch_list=self.db.watch_list.get_by_id_for_update(id=trade_position.watch_list_id,uow=uow)


        self._release_resources(
            order=order,
            real_order=real_order,
            trade_position=trade_position,
            watch_list=watch_list,
            uow=uow
        )

        self._record_execution(
            order=order,
            real_order=real_order,
            trade_position=trade_position,
            watch_list=watch_list,
            uow=uow
        )
        if real_order is not None:
            order_final_status=real_order.status
            filled_qty=real_order.quantity-real_order.remaining_quantity
            avg_traded_price=real_order.avg_traded_price
        else:
            order_final_status=OrderStatus.EXPIRED
            filled_qty=0
            avg_traded_price=0

        self.db.normal_order.update_by_id(
            id=order.id,
            data=UpdateNormalOrderDTO(
                status=order_final_status,
                filled_qty=filled_qty,
                avg_traded_price=avg_traded_price,
                completed_at=Clock.now(),
                completed_session_id=trade_position.session_id
            )
        )
        
    def _release_resources(self,order:NormalOrder,real_order:Optional[BrokerOrderInfo],trade_position:TradePosition,watch_list:WatchList,uow:UnitOfWork):
        if real_order is not None:
            fill_qty =min(order.requested_qty, real_order.quantity - real_order.remaining_quantity)
        else:
            fill_qty=0

        # SELL SIDE LOGIC
        if order.intent in (Intent.SCALE_OUT,Intent.EXIT):

            total_qty = trade_position.add_on_total_quantity
            release_qty = fill_qty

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

                    watch_list.addon_positions_active -= release_count

            else:
                release_count = int(math.ceil(trade_position.add_on_count))
                watch_list.addon_positions_filled -= release_count
                trade_position.add_on_count = 0.0
                trade_position.add_on_total_quantity = 0

        # BUY SIDE LOGIC
        else:
            remaining_capital=apply_floor_policy(order.allocated_capital*(fill_qty/order.requested_qty))

            if order.intent == Intent.SCALE_IN:
                trade_position.add_on_total_quantity += fill_qty

            if real_order.status!=OrderStatus.EXECUTED and fill_qty!=order.requested_qty:
                self.reservation_manager.release_capital(capital=remaining_capital,trade_position_id=trade_position.id,uow=uow)

            else:
                self.reservation_manager.deactivate_reservation(trade_position_id=trade_position.id,uow=uow)


        # Validate
        if trade_position.add_on_total_quantity < 0 or trade_position.add_on_count < -1e-6:
            raise InconsistentInternalStateError("Sync Service",
                f"inconsistent state for trade position: {trade_position}")

        self.db.trade_position.update_by_id(
            id=trade_position.id,
            data=UpdateTradePositionDTO(
                add_on_count=trade_position.add_on_count,
                add_on_total_quantity=trade_position.add_on_total_quantity
            ),
            uow=uow
        )

    

    def _record_execution(self,order:NormalOrder,real_order:Optional[BrokerOrderInfo],trade_position:TradePosition,watch_list:WatchList,uow:UnitOfWork):
        if real_order is None:
            return

        fill_qty = real_order.quantity - real_order.remaining_quantity
        fill_price = real_order.avg_traded_price

        if order.intent in (Intent.ENTER,Intent.SCALE_IN):
            #Update Quantity IN
            total_qty_in=trade_position.totay_qty_in
            denom = total_qty_in + fill_qty
            if denom > 0:
                trade_position.avg_entry_price = (
                    (trade_position.avg_entry_price * total_qty_in)
                    + (fill_price * fill_qty)
                ) / denom
            
            trade_position.totay_qty_in+=fill_qty
            
        else:

            #Update Quantity OUT
            total_qty_out=trade_position.total_qty_out
            denom = total_qty_out + fill_qty
            if denom > 0:
                trade_position.avg_exit_price = (
                    (trade_position.avg_exit_price * total_qty_out)
                    + (fill_price * fill_qty)
                ) / denom
            
            trade_position.total_qty_out+=fill_qty


            #Updating Realized pnl and pct
            if trade_position.exposure_side==ExposureSide.LONG:
                pnl = (fill_price - trade_position.avg_entry_price)

            else:
                pnl= (trade_position.avg_entry_price-fill_price)

            order_pnl=pnl * fill_qty
            order_pct = round(pnl * 100.0 /trade_position.avg_entry_price, 2)

            realized_pnl,realized_pct=combine_pnl_pct(
                pct1=trade_position.realized_pct,
                pnl1=trade_position.realized_pnl,
                pct2=order_pct,
                pnl2=order_pnl
            )

            trade_position.realized_pct=realized_pct
            trade_position.realized_pnl=realized_pnl


        self.db.trade_position.update_by_id(
            id=trade_position.id,
            data=UpdateTradePositionDTO(
                avg_entry_price=trade_position.avg_entry_price,
                avg_exit_price=trade_position.avg_exit_price,
                total_qty_in=trade_position.totay_qty_in,
                total_qty_out=trade_position.total_qty_out,
                realized_pct=trade_position.realized_pct,
                realized_pnl=trade_position.realized_pnl
                ),
            uow=uow
        )

    



    def _reconcile_orders(self,trade_position:TradePosition,uow:UnitOfWork):

        active_orders = self.db.normal_order.find_active_by_trade_position_id(
            trade_position_id=trade_position.id, uow=uow
        )

        for order in active_orders:
            


    def _reconcile_order(self,order:NormalOrder,trade_position:TradePosition,uow:UnitOfWork):
        order=self.db.normal_order.get_by_id_for_update(id=order.id,uow=uow)
        real_order=self.broker.get_order_info_by_id(
            order_id=order.broker_transaction_id
        )
        



    
    def _reconcile_inventory(self,order:NormalOrder,real_order:BrokerOrderInfo,trade_position:TradePosition,watch_list:WatchList,uow:UnitOfWork):

        fill_qty =min(order.requested_qty, real_order.quantity - real_order.remaining_quantity)

        remaining_qty=real_order.remaining_quantity

        # SELL SIDE LOGIC
        if order.intent in (Intent.SCALE_OUT,Intent.EXIT):

            total_qty = trade_position.add_on_total_quantity
            release_qty = fill_qty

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

                    watch_list.addon_positions_active -= release_count

            else:
                release_count = int(math.ceil(trade_position.add_on_count))
                watch_list.addon_positions_filled -= release_count
                trade_position.add_on_count = 0.0
                trade_position.add_on_total_quantity = 0

        # BUY SIDE LOGIC
        else:
            remaining_capital=apply_floor_policy(order.allocated_capital*(fill_qty/order.requested_qty))

            if order.intent == Intent.SCALE_IN:
                trade_position.add_on_total_quantity += fill_qty

            if real_order.status!=OrderStatus.EXECUTED and fill_qty!=order.requested_qty:
                self.reservation_manager.release_capital(capital=remaining_capital,trade_position_id=trade_position.id,uow=uow)

            else:
                self.reservation_manager.deactivate_reservation(trade_position_id=trade_position.id,uow=uow)


        # Validate
        if trade_position.add_on_total_quantity < 0 or trade_position.add_on_count < -1e-6:
            raise InconsistentInternalStateError("Sync Service",
                f"inconsistent state for trade position: {trade_position}")

        self.db.trade_position.update_by_id(
            id=trade_position.id,
            data=UpdateTradePositionDTO(
                add_on_count=trade_position.add_on_count,
                add_on_total_quantity=trade_position.add_on_total_quantity
            ),
            uow=uow
        )


    def _reconcile_trade_position(self,order:NormalOrder,real_order:BrokerOrderInfo,trade_position:TradePosition,uow:UnitOfWork):
        trade_position=self.db.trade_position.get_by_id_for_update(id=trade_position.id,uow=uow)

        fill_qty = real_order.quantity - real_order.remaining_quantity
        fill_price = real_order.avg_traded_price

        if order.intent in (Intent.ENTER,Intent.SCALE_IN):
            #Update Quantity IN
            total_qty_in=trade_position.totay_qty_in
            denom = total_qty_in + fill_qty
            if denom > 0:
                trade_position.avg_entry_price = (
                    (trade_position.avg_entry_price * total_qty_in)
                    + (fill_price * fill_qty)
                ) / denom
            
            trade_position.totay_qty_in+=fill_qty
            
        else:

            #Update Quantity OUT
            total_qty_out=trade_position.total_qty_out
            denom = total_qty_out + fill_qty
            if denom > 0:
                trade_position.avg_exit_price = (
                    (trade_position.avg_exit_price * total_qty_out)
                    + (fill_price * fill_qty)
                ) / denom
            
            trade_position.total_qty_out+=fill_qty


            #Updating Realized pnl and pct
            if trade_position.exposure_side==ExposureSide.LONG:
                pnl = (fill_price - trade_position.avg_entry_price)

            else:
                pnl= (trade_position.avg_entry_price-fill_price)

            order_pnl=pnl * fill_qty
            order_pct = round(pnl * 100.0 /trade_position.avg_entry_price, 2)

            realized_pnl,realized_pct=combine_pnl_pct(
                pct1=trade_position.realized_pct,
                pnl1=trade_position.realized_pnl,
                pct2=order_pct,
                pnl2=order_pnl
            )

            trade_position.realized_pct=realized_pct,
            trade_position.realized_pnl=realized_pnl


        self.db.trade_position.update_by_id(
            id=trade_position.id,
            data=UpdateTradePositionDTO(
                avg_entry_price=trade_position.avg_entry_price,
                avg_exit_price=trade_position.avg_exit_price,
                total_qty_in=trade_position.totay_qty_in,
                total_qty_out=trade_position.total_qty_out,
                realized_pct=trade_position.realized_pct,
                realized_pnl=trade_position.realized_pnl
                ),
            uow=uow
        )

  
    
    



    def reconcile_manual_interventions(self):
        with UnitOfWork(self.db_manager) as uow:
            trade_positions=self.db.trade_position.find_all_active(uow=uow)
            for tp in trade_positions:
                orders=self.db.normal_order.find_all_active_by_trade_position_id(trade_position_id=tp.id,uow=uow)


    def _reconcile_human_intervention_for_order(self,order_id:int):
        with UnitOfWork(self.db_manager) as uow:
            order=self.db.normal_order.get_by_id_for_update(id=order_id,uow=uow)
            trade_position=self.db.trade_position.get_by_id(id=order.trade_position_id,uow=uow)
            if not is_active(order.status):
                return 
            
            real_order=self.broker.get_order_info_by_id(order_id=order.broker_transaction_id)
            if real_order is None:
                return  
            self._reconcile_modify_intervention_for_order(order=order,real_order=real_order,trade_position=trade_position,uow=uow)
            self._reconcile_cancel_intervention_for_order(order=order,real_order=real_order,trade_position=trade_position,uow=uow)


    def _reconcile_modify_intervention_for_order(self,order:NormalOrder,real_order:BrokerOrderInfo,trade_position:TradePosition,uow:UnitOfWork):
        
        if (
            order.order_type == real_order.order_type
            and order.limit_price == real_order.limit_price
            and order.stop_price == real_order.stop_price
            and order.quantity == real_order.quantity
        ):
            return
    
        
        if not self.intervention_policy.allow_human_override:
            #check strategy
            #auto cancel
            #alert
            return 
    
        
        human_decision = ExternalDecision(reasoning="Human manually modified")
        human_decision_record = DecisionRecord(
            actor=Actor.HUMAN,
            decision_info=human_decision,
            trade_position_id=trade_position.id,
            session_id=trade_position.session_id
        
        )
        human_record_id = self.db.decision_record.create(
            record=human_decision_record, uow=uow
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
            request=UpdateNormalOrder(
                id=order.id,
                order_type=real_order.order_type,
                limit_price=real_order.limit_price,
                stop_price=real_order.stop_price,
                quantity=real_order.quantity
            ),
            execution_order=0,
            trade_position_id=trade_position.id,
            session_id=trade_position.session_id,
            status=ActionStatus.SUCCESS,
            transition=transition,
            decision_record_id=human_record_id,
            completed_at=Clock.now()
        )
        self.db.action_record.create(action_record=action, uow=uow)

        # Update local DB
        self.db.normal_order.update_by_id(
            id=order.id,
            data=UpdateNormalOrderDTO(
                order_type=real_order.order_type,
                limit_price=real_order.limit_price,
                stop_price=real_order.stop_price
                # quantity=real_order.quantity
            ),
            uow=uow
        )

    def _reconcile_cancel_intervention_for_order(self,order:NormalOrder,real_order:BrokerOrderInfo,trade_position:TradePosition,uow:UnitOfWork):
        
        if (
            order.status!=OrderStatus.CANCEL_REQUESTED and
            real_order.status==OrderStatus.CANCELED
        ):
            return
    
        
        if not self.intervention_policy.allow_human_override:
            #check strategy
            #auto cancel
            #alert
            return 
    
        
        human_decision = ExternalDecision(reasoning="Human manually cancelled")
        human_decision_record = DecisionRecord(
            actor=Actor.HUMAN,
            decision_info=human_decision,
            trade_position_id=trade_position.id,
            session_id=trade_position.session_id
        
        )
        human_record_id = self.db.decision_record.create(
            record=human_decision_record, uow=uow
        )

        # PRE & POST snapshots
        pre_state = copy.deepcopy(order)
        if pre_state is not None:
            pre_state=asdict(pre_state)
        post_state = None

        transition = TransitionSnapshot(pre_state=pre_state, post_state=post_state)

        # Log action
        action = ActionRecord(
            request=CancelNormalOrder(
                id=order.id
            ),
            execution_order=0,
            trade_position_id=trade_position.id,
            session_id=trade_position.session_id,
            status=ActionStatus.SUCCESS,
            transition=transition,
            decision_record_id=human_record_id,
            completed_at=Clock.now()
        )
        self.db.action_record.create(action_record=action, uow=uow)

        # Update local DB
        self.db.normal_order.update_by_id(
            id=order.id,
            data=UpdateNormalOrderDTO(
                status=OrderStatus.CANCELED,
            ),
            uow=uow
        )
