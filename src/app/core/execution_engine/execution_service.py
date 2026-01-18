from repository.containers import AllDBContainer
from repository.base import UnitOfWork,DBManagerInterface

from broker.interface import BrokerInterface
from data_fetcher.market import MarketDataFetcher
from dtos.persistence import UpdateWatchListDTO,UpdateNormalOrderDTO,UpdateDiscretionaryOrderRequestDTO,UpdateOCOTriggerDTO,UpdateSnapshotDTO
from models.domain import NormalOrder,DiscretionaryOrderRequest,OCOTrigger,TradePosition,WatchList

from models.memory import PlaceNormalOrder,PlaceDiscretionaryOrderRequest,ActionRequest,PlaceDiscretionaryOrder,PlaceOCOTrigger,UpdateNormalOrder,UpdateDiscretionaryOrderRequest,CancelNormalOrder,CancelDiscretionaryOrderRequest,UpdateTrigger,CancelOCOTrigger,ActionRecord
from models.memory import SessionSnapshot,NormalOrderSnapshot,TriggerSnapshot,DiscretionaryOrderRequestSnapshot
from models.domain import Reservation
from models.execution import PlaceNormalOrderExecutionContext
from core.execution_engine.position_calculator import PositionCalculator
from constants.agent import Intent,DiscretionaryRequestStatus
from constants.market import ExposureSide
from constants.order import Side,OrderStatus


from core.execution_engine.reservation_manager import ReservationManager
from dtos.broker import *

from data_fetcher.market import MarketDataFetcher
from utils import to_minor,generate_client_uid



from typing import Any,Dict,Tuple

from errors.errors import *
from core.time import Clock
import threading 



def derive_order_side(exposure_side:ExposureSide,intent:Intent)->Side:
    if exposure_side==ExposureSide.LONG:
        if intent in (Intent.ENTER,Intent.SCALE_IN):
            return Side.BUY
        else:
            return Side.SELL
        
    else:
        if intent in (Intent.ENTER,Intent.SCALE_IN):
            return Side.SELL
        else:
            return Side.BUY

def derive_trigger_side(exposure_side:ExposureSide)->Side:
    if exposure_side==ExposureSide.LONG:
        return Side.SELL
    else:
        return Side.BUY
    

class ExecutionService:
    def __init__(self, broker: BrokerInterface, data_fetcher:MarketDataFetcher,db_manager: DBManagerInterface, db: AllDBContainer,reservation_manager:ReservationManager):
        self.broker = broker
        self.db_manager=db_manager
        self.db = db
        self.reservation_manager=reservation_manager
        self.data_fetcher=data_fetcher

   

    def place_normal_order_pre_execution(self, action: ActionRecord) -> PlaceNormalOrderExecutionContext:

        request = action.request

        if not isinstance(request, PlaceNormalOrder):
            raise InternalCrashError("Execution Service:Normal order pre execution",f"Invalid request-{type(request)}")

        with UnitOfWork(self.db_manager) as uow:

            trade_position = self.db.trade_position.get_by_id(
                id=action.trade_position_id, uow=uow
            )
            watch_item = self.db.watch_item.get_by_id(
                id=trade_position.watch_item_id, uow=uow
            )
            watch_list = self.db.watch_list.get_by_id_for_update(
                id=trade_position.watch_list_id, uow=uow
            )

            exit_trigger = self.db.oco_trigger.find_active_by_trade_position_id(
                trade_position_id=trade_position.id, uow=uow
            )

            market_price = to_minor(
                self.data_fetcher.get_realtime_price(
                    symbol=watch_item.symbol,
                    exchange=watch_item.exchange,
                    segment=watch_item.segment
                )
            )

            holding = self.broker.get_holdings_info_by_symbol_segment_exchange(
                symbol=watch_item.symbol,
                exchange=watch_item.exchange,
                segment=watch_item.segment
            )
            
            order=self.db.normal_order.find_active_by_last_action_id(last_action_id=action.id,uow=uow)

            if order is not None:
                raise InternalCrashError()


            if request.intent in (Intent.ENTER, Intent.SCALE_IN):

                reservation = self.reservation_manager.get_or_create_reservation(
                    trade_position_id=trade_position.id, uow=uow
                )

                quantity, cost = PositionCalculator.calculate_position_size(
                    market_price=market_price,
                    available_capital=reservation.available_capital,
                    order_request=request,
                    exposure_side=trade_position.exposure_side,
                    watch_list=watch_list,
                    exit_trigger=exit_trigger,
                    holding=holding
                )

                if quantity == 0:
                    if reservation.available_capital!=reservation.max_capital:

                        raise ReservationExhaustedError(
                            "Executor:PlaceNormalOrder",
                            "Insufficient reserved capital"
                        )
                    raise InsufficientCapitalError(
                        "Execution Service",
                        "Insuffiecient Internal capital"
                    )

                self.reservation_manager.lock_capital(
                    capital=cost,
                    trade_position_id=trade_position.id,
                    uow=uow
                )

            else:
                quantity, cost = PositionCalculator.calculate_position_size(
                    market_price=market_price,
                    available_capital=0,
                    order_request=request,
                    exposure_side=trade_position.exposure_side,
                    watch_list=watch_list,
                    exit_trigger=exit_trigger,
                    holding=holding
                )

            client_order_id = generate_client_uid()

            order_side=derive_order_side(
                    exposure_side=trade_position.exposure_side,
                    intent=request.intent
                )

            order = NormalOrder(
                trade_position_id=trade_position.id,
                client_order_id=client_order_id,
                side=order_side,
                quantity=quantity,
                order_type=request.order_type,
                limit_price=request.limit_price,
                stop_price=request.stop_price,
                intent=request.intent,
                exposure_side=trade_position.exposure_side,
                capital_allocated=cost,
                created_session_id=trade_position.session_id,
                status=OrderStatus.PLACEMENT_REQUESTED,
                last_action_id=action.id
            )

            order.id = self.db.normal_order.create(order=order, uow=uow)

        return PlaceNormalOrderExecutionContext(
            order_id=order.id,
            trade_position_id=trade_position.id,
            session_id=trade_position.session_id,
            symbol=watch_item.symbol,
            exchange=watch_item.exchange,
            segment=watch_item.segment,
            order_type=request.order_type,
            limit_price=request.limit_price,
            stop_price=request.stop_price,
            validity=request.validity,
            exposure_side=trade_position.exposure_side,
            resolved_quantity=quantity,
            resolved_side=order_side,
            estimated_cost=cost,
            locked_capital=cost,
            client_order_id=client_order_id
        )


    def place_normal_order_execution(self, ctx: PlaceNormalOrderExecutionContext) -> PlaceNormalOrderExecutionContext:



        broker_req = BrokerPlaceOrderRequest(
            client_order_id=ctx.client_order_id,
            symbol=ctx.symbol,
            exchange=ctx.exchange,
            segment=ctx.segment,
            exposure_side=ctx.exposure_side,
            quantity=ctx.resolved_quantity,
            side=ctx.resolved_side,
            order_type=ctx.order_type,
            validity=ctx.validity,
            limit_price=ctx.limit_price,
            stop_price=ctx.stop_price
        )

        response = self.broker.place_order(request=broker_req)
        ctx.broker_transaction_id = response.id

        return ctx

    
    def place_normal_order_post_execution(self, ctx: PlaceNormalOrderExecutionContext) -> NormalOrder:
        

        with UnitOfWork(self.db_manager) as uow:

            self.db.normal_order.update_by_id(
                id=ctx.order_id,
                data=UpdateNormalOrderDTO(
                    broker_transaction_id=ctx.broker_transaction_id,
                    status=OrderStatus.PENDING,
                    completed_at=Clock.now(),
                    completed_session_id=ctx.session_id
                ),
                uow=uow
            )
            
            self.reservation_manager.commit_capital(
                capital=ctx.locked_capital,
                trade_position_id=ctx.trade_position_id,
                uow=uow
            )

            order = self.db.normal_order.get_by_id(
                id=ctx.order_id, uow=uow
            )

        return order





    def place_normal_order(self, action: ActionRecord) -> NormalOrder:
        ctx = self.place_normal_order_pre_execution(action)
        ctx = self.place_normal_order_execution(ctx)
        return self.place_normal_order_post_execution(ctx)
    

    def place_dr_request(self,action:ActionRecord)->DiscretionaryOrderRequest:

        request=action.request

        if not isinstance(request, PlaceDiscretionaryOrderRequest):
            raise InternalCrashError("Execution Service:DR request placement",f"Invalid request-{type(request)}")
        
        with UnitOfWork(self.db_manager) as uow:

            if request.intent in (Intent.SCALE_IN,Intent.ENTER):
                self.reservation_manager.get_or_create_reservation(trade_position_id=action.trade_position_id,uow=uow)

            # Create virtual request
            dr_request = DiscretionaryOrderRequest(
                intent=request.intent,
                instruction=request.instruction,
                status=DiscretionaryRequestStatus.PENDING,
                validity=request.validity,
                created_session_id=action.session_id,
                trade_position_id=action.trade_position_id,
                last_action_id=action.id
            )

            dr_request.id = self.db.discretionary_order_request.create(
                dr_request=dr_request, 
                uow=uow
                )

        return dr_request
    
    def place_oco_trigger(
        self,
        action:ActionRecord
    ):
        """

        Create a OCO Trigger Internally, Will not placed the trigger in broker side immediately
        It create trigger and mark it as planned, when holding is updated,
        active trigger will fetched and if status is planned , new trigger will placed with holding quantity
        or else if trigger in pending, trigger is updated the quantity to match holding


        """
        request=action.request
        with UnitOfWork(self.db_manager) as uow:

            trade_position=self.db.trade_position.get_by_id(id=action.trade_position_id,uow=uow)
            trigger_side=derive_trigger_side(exposure_side=trade_position.exposure_side)
            existing_trigger=self.db.oco_trigger.find_active_by_trade_position_id(trade_position_id=action.trade_position_id,uow=uow)

            if existing_trigger:
                raise InternalCrashError("Executor:Place oco trigger",f"Already a trigger exists but new trigger request is received:{action}")

            trigger = OCOTrigger(
        
                side=trigger_side,
                status=OrderStatus.PLANNED,
                exposure_side=trade_position.exposure_side,
                validity=request.validity,

                trade_position_id=action.trade_position_id,
                created_session_id=action.session_id,
                last_action_id=action.id,

                stop_loss=request.stop_loss,
                take_profit=request.take_profit,
            )

            trigger_id = self.db.oco_trigger.create(
                oco_trigger=trigger, 
                uow=uow
                )
            trigger.id = trigger_id
          

        return trigger
    

    # ----------------------------------------------------------------------
    def cancel_normal_order(
        self,
        action:ActionRecord
    ):

        request=action.request

        with UnitOfWork(self.db_manager) as uow:
            order = self.db.normal_order.get_by_id_for_update(
                id=request.id, uow=uow
            )
            trade_position = self.db.trade_position.get_by_id(
                id=action.trade_position_id, uow=uow
            )
            watchlist = self.db.watch_list.get_by_id_for_update(
                id=trade_position.watch_list_id, uow=uow
            )

            if order.status not in (OrderStatus.PLANNED,OrderStatus.PENDING,OrderStatus.PARTIAL_FILLED):
                raise OrderAlreadyExecuted(
                    "Order Executor",
                    "Cannot Cancel the order: this order is already fully executed."
                )
            


            self.db.normal_order.update_by_id(
                id=order.id,
                data=UpdateNormalOrderDTO(
                    status=OrderStatus.CANCEL_REQUESTED,
                    last_action_id=action.id
                ))
            

            response=self.broker.cancel_order_by_id(id=order.broker_transaction_id)

            with UnitOfWork(self.db_manager) as uow:
                #Here i need to reconcile on on order status change
                self.db.normal_order.update_by_id(
                    id=order.id,
                    data=UpdateNormalOrderDTO(
                        status=OrderStatus.CANCELED,
                        completed_at=Clock.now(),
                        completed_session_id=trade_position.session_id
                    ))
                
                

    def cancel_discretionary_request(
        self,
        action:ActionRecord
    ):
        request=action.request

        with UnitOfWork(self.db_manager) as uow:
            dr_request = self.db.discretionary_order_request.get_by_id_for_update(
                id=request.id, uow=uow
            )

            if dr_request.status!=DiscretionaryRequestStatus.PENDING:
                raise OrderAlreadyExecuted(
                            "Order Executor",
                            "Cannot Cancel the order: this order is already fully executed."
                        )

            self.db.discretionary_order_request.update_by_id(
                id=request.id,
                data=UpdateDiscretionaryOrderRequestDTO(
                    status=DiscretionaryRequestStatus.CANCELED,
                    completed_at=Clock.now(),
                    completed_session_id=action.session_id,
                    last_action_id=action.id
                    ),
                uow=uow
            )

        return None
    

    def cancel_oco_trigger(
        self,
        action:ActionRecord
    ):
        request=action.request

        with UnitOfWork(self.db_manager) as uow:

            trigger = self.db.oco_trigger.get_by_id_for_update(
                id=request.id, 
                uow=uow
            )

            if trigger.status not in(OrderStatus.PLANNED,OrderStatus.PENDING,OrderStatus.PARTIAL_FILLED):
                raise OrderAlreadyExecuted(
                    "Order Executor",
                    "Cannot Cancel the Trigger: this Trigger is already fully executed."
                )
            
            self.db.normal_order.update_by_id(
                id=trigger.id,
                data=UpdateOCOTriggerDTO(
                    status=OrderStatus.CANCEL_REQUESTED,
                    last_action_id=action.id
                ))
            
        self.broker.cancel_trigger_by_id(request=BrokerCancelTriggerRequest(trigger_id=trigger.id))

        with UnitOfWork(self.db_manager) as uow:

            self.db.oco_trigger.update_by_id(
                id=trigger.id,
                data=UpdateOCOTriggerDTO(
                    status=OrderStatus.CANCELED,
                    completed_at=Clock.now(),
                    completed_session_id=action.session_id
                ))
            
        return None



    





