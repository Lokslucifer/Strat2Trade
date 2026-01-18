from repository.containers import AllDBContainer
from repository.base import UnitOfWork,DBManagerInterface

from broker.interface import BrokerInterface
from data_fetcher.market import MarketDataFetcher
from dtos.persistence import UpdateWatchListDTO,UpdateNormalOrderDTO,UpdateDiscretionaryOrderRequestDTO,UpdateTriggerDTO,UpdateSnapshotDTO
from models.domain import NormalOrder,DiscretionaryOrderRequest,Trigger,TradePosition,WatchList

from models.memory import PlaceNormalOrder,PlaceDiscretionaryOrderRequest,ActionRequest,PlaceDiscretionaryOrder,PlaceTrigger,UpdateNormalOrder,UpdateDiscretionaryOrderRequest,CancelNormalOrder,CancelDiscretionaryOrderRequest,UpdateTrigger,CancelTrigger,ActionRecord
from models.memory import SessionSnapshot,NormalOrderSnapshot,TriggerSnapshot,DiscretionaryOrderRequestSnapshot
from models.domain import Reservation
from models.execution import NormalOrderExecutionContext
from core.execution_engine.position_calculator import PositionCalculator
from constants.agent import Intent,DiscretionaryRequestStatus,ExposureSide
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

   

    def normal_order_pre_execution(self, action: ActionRecord) -> NormalOrderExecutionContext:

        request = action.request

        if not isinstance(request, PlaceNormalOrder):
            raise InternalCrashError("Execution Service:Normal order pre execution",f"Invalid request-{type(request)}")

        with UnitOfWork(self.db_manager) as uow:

            trade_position = self.db.trade_position.get_trade_position_by_id(
                id=action.trade_position_id, uow=uow
            )
            watch_item = self.db.watch_item.get_watch_item_by_id(
                id=trade_position.watch_item_id, uow=uow
            )
            watch_list = self.db.watch_list.get_watch_list_by_id_for_update(
                id=trade_position.watch_list_id, uow=uow
            )

            exit_trigger = self.db.trigger.find_one_active_trigger_by_trade_position_id(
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
                capital_allocated=cost,
                created_session_id=trade_position.session_id,
                status=OrderStatus.PLACEMENT_REQUESTED,
                last_action_id=action.id
            )

            order.id = self.db.normal_order.create_normal_order(order=order, uow=uow)

            return NormalOrderExecutionContext(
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
                resolved_quantity=quantity,
                resolved_side=order_side,
                estimated_cost=cost,
                locked_capital=cost,
                client_order_id=client_order_id
            )


    def normal_order_execution(self,ctx:NormalOrderExecutionContext):

        try:
            broker_req=BrokerPlaceOrderRequest(
                
                client_order_id=ctx.client_order_id,
                symbol=ctx.symbol,
                exchange=ctx.exchange,
                segment=ctx.segment,
                quantity=ctx.resolved_quantity,
                side=ctx.resolved_side,
                order_type=ctx.order_type,
                validity=ctx.validity,
                limit_price=ctx.limit_price,
                stop_price=ctx.stop_price
                
            )
            # Place real broker order
            response = self.broker.place_order(
                request=broker_req
            )

            ctx.broker_transaction_id=response.id

        except Exception as e:

            with UnitOfWork(self.db_manager) as uow:

                self.reservation_manager.unlock_capital(
                    capital=ctx.locked_capital,
                    trade_position_id=ctx.trade_position_id,
                    uow=uow
                    )
                
                self.db.normal_order.update_normal_order_by_id(
                    id=ctx.order_id,
                    data=UpdateNormalOrderDTO(
                        status=OrderStatus.REJECTED,
                        completed_at=Clock.now(),
                        completed_session_id=ctx.session_id,
                        error_msg=str(e)
                        ),
                    uow=uow)
                raise 

        return ctx
    
    
    def normal_order_post_execution(self,ctx:NormalOrderExecutionContext):
        with UnitOfWork(self.db_manager) as uow:
            self.reservation_manager.commit_capital(
                capital=ctx.locked_capital,
                trade_position_id=ctx.trade_position_id,
                uow=uow
                )

            self.db.normal_order.update_normal_order_by_id(
                id=ctx.order_id,
                data=UpdateNormalOrderDTO(
                    broker_transaction_id=ctx.broker_transaction_id,
                    status=OrderStatus.PENDING,
                    completed_at=Clock.now(),
                    completed_session_id=ctx.session_id
                ))

            order=self.db.normal_order.get_normal_order_by_id(id=ctx.order_id,uow=uow)
        
        return order




    def execute_normal_order(
        self,
        action:ActionRecord
    )->NormalOrder:
        """Send actual broker order and update filled counters only."""
        
        ctx=self.normal_order_pre_execution(action=action)
        ctx=self.normal_order_execution(ctx=ctx)
        return self.normal_order_post_execution(ctx=ctx)

       


    # ----------------------------------------------------------------------

    def place_dr_long_enter_request(
        self,
        request:PlaceDiscretionaryOrderRequest,
        trade_position_id:int,
        action_id:int
        
    )->DiscretionaryOrderRequest:
        """Create a virtual discretionary add-on request. This reserves funds (open++)."""
   

        with UnitOfWork(self.db_manager) as uow:

            trade_position = self.db.trade_position.get_trade_position_by_id(id=trade_position_id, uow=uow)

            self.reservation_manager.get_or_create_reservation(trade_position_id=trade_position_id,uow=uow)

            # Create virtual request
            order = DiscretionaryOrderRequest(
                trade_position_id=trade_position_id,
                side=request.side,
                intent=request.intent,
                instruction=request.instruction,
                status=OrderStatus.PENDING,
                validity=request.validity,
                created_session_id=trade_position.session_id,
                last_action_id=action_id
            )

            order.id = self.db.discretionary_order_request.create_discretionary_order_request_order(order, uow)


        return order
    

    # ----------------------------------------------------------------------

    def place_normal_long_exit_order(
        self,
        request:PlaceNormalOrder,
        trade_position_id:int,
        action_id:int
    ):
        """Place a real (normal or discretionary) sell-side broker order."""

        # if request.intent not in (Intent.EXIT, Intent.MANAGE):
        #     raise InternalInvalidRequestError(
        #         "Order Executor: Place Normal Sell Order",
        #         f"Invalid order intent received: {request.intent}"
        #     )

        with UnitOfWork(self.db_manager) as uow:

            trade_position = self.db.trade_position.get_trade_position_by_id(
                id=trade_position_id, uow=uow
            )
            watch_item = self.db.watch_item.get_watch_item_by_id(
                id=trade_position.watch_item_id, uow=uow
            )

            exit_trigger = self.db.trigger.find_one_active_trigger_by_trade_position_id(
                trade_position_id=trade_position.id, uow=uow
            )
            
            if exit_trigger is None:
                raise InternalNonCrashError(
                    "PositionManager -> Position sizing (BUY)",
                    f"Cannot proceed: no active exit trigger found for {watch_item.symbol}. "
                    f"An active exit trigger is required to perform this SELL operation. "
                    f"Request: {request}"
                )

            
            market_price=to_minor(self.data_fetcher.get_realtime_price(
                                                symbol=watch_item.symbol,
                                                exchange=watch_item.exchange,
                                                segment=watch_item.segment
                                            ))

            holding=self.broker.get_holdings_info_by_symbol_segment_exchange(
                                                symbol=watch_item.symbol,
                                                exchange=watch_item.exchange,
                                                segment=watch_item.segment
                                            )

            # Compute sell quantity
            quantity = PositionCalculator.calculate_position_size_for_sell(
                market_price=market_price,
                order_request=request,
                trade_position=trade_position,
                exit_trigger=exit_trigger,
                holding=holding

            )

                      # Save order
            client_order_id=generate_client_uid()
            order = NormalOrder(
                trade_position_id=trade_position_id,
                client_order_id=client_order_id,

                side=request.side,
                quantity=quantity,
                order_type=request.order_type,
                limit_price=request.limit_price,
                stop_price=request.stop_price,
                
                intent=request.intent,
             
                created_session_id=trade_position.session_id,
                status=OrderStatus.PLACEMENT_REQUESTED,

                last_action_id=action_id
    
            )
            order.id=self.db.normal_order.create_normal_order(order=order,uow=uow)
        try:

            broker_req=BrokerPlaceOrderRequest(
                
                client_order_id=client_order_id,
                symbol=watch_item.symbol,
                exchange=watch_item.exchange,
                segment=watch_item.segment,
                quantity=quantity,
                side=request.side,
                order_type=request.order_type,
                validity=request.validity,
                limit_price=request.limit_price,
                stop_price=request.stop_price
                
            )
            # Place real broker order
            response = self.broker.place_order(
                request=broker_req
            )

        except Exception as e:
            with UnitOfWork(self.db_manager) as uow:
                self.db.normal_order.update_normal_order_by_id(
                    id=order.id,
                    data=UpdateNormalOrderDTO(
                        status=OrderStatus.REJECTED,
                        completed_at=Clock.now(),
                        completed_session_id=trade_position.session_id,
                        error_msg=str(e)
                        ),
                    uow=uow)
                raise 

        # Save order

        with UnitOfWork(self.db_manager) as uow:

            self.db.normal_order.update_normal_order_by_id(id=order.id,
                                                            data=UpdateNormalOrderDTO(
                                                                broker_transaction_id=response.id,
                                                                status=OrderStatus.PENDING,
                                                                completed_at=Clock.now(),
                                                                completed_session_id=trade_position.session_id
                                                            ))
        return order



    # ----------------------------------------------------------------------


    def place_dr_long_exit_request(
        self,
        request:PlaceDiscretionaryOrderRequest,
        trade_position_id:int,
        action_id:int
    ):
        """Create a virtual discretionary sell order request (EXIT or MANAGE)."""

        with UnitOfWork(self.db_manager) as uow:

            trade_position=self.db.trade_position.get_trade_position_by_id(id=trade_position_id,uow=uow)

            # Create virtual request
            order = DiscretionaryOrderRequest(
                trade_position_id=trade_position_id,
                side=request.side,
                intent=request.intent,
                instruction=request.instruction,
                status=OrderStatus.PENDING,
                validity=request.validity,
                created_session_id=trade_position.session_id,
                last_action_id=action_id
            )

            order.id = self.db.discretionary_order_request.create_discretionary_order_request_order(
                order=order,
                uow=uow
            )

        return order
    

    def place_trigger(
        self,
        request:PlaceTrigger,
        trade_position_id:int,
        action_id:int
    ):


        with UnitOfWork(self.db_manager) as uow:

            trade_position=self.db.trade_position.get_trade_position_by_id(id=trade_position_id,uow=uow)

            trigger = Trigger(
                trade_position_id=trade_position_id,
                stop_loss=request.stop_loss,
                take_profit=request.take_profit,
                created_session_id=trade_position.session_id,
                last_action_id=action_id
            )

            trigger_id = self.db.trigger.create_trigger(trigger=trigger, uow=uow)
            trigger.id = trigger_id
          

        return trigger
    
    def cancel_normal_order(
        self,
        request:CancelNormalOrder,
        trade_position_id:int,
        action_id:int
    ):

        with UnitOfWork(self.db_manager) as uow:
            order = self.db.normal_order.get_normal_order_by_id_for_update(
                id=request.id, uow=uow
            )
            trade_position = self.db.trade_position.get_trade_position_by_id(
                id=trade_position_id, uow=uow
            )
            watchlist = self.db.watch_list.get_watch_list_by_id_for_update(
                id=trade_position.watch_list_id, uow=uow
            )

            if order.status not in(OrderStatus.TRANSIT,OrderStatus.PENDING,OrderStatus.PARTIAL_FILLED):
                raise OrderAlreadyExecuted(
                    "Order Executor",
                    "Cannot Cancel the order: this order is already fully executed."
                )
            
            prev_status=order.status

            
            self.db.normal_order.update_normal_order_by_id(
                id=order.id,
                data=UpdateNormalOrderDTO(
                    status=OrderStatus.CANCEL_REQUESTED,
                    last_action_id=action_id
                ))
            
        try:
            response=self.broker.cancel_order_by_id(id=order.broker_transaction_id)
        
        except Exception as e:
                self.db.normal_order.update_normal_order_by_id(
                    id=order.id,
                    data=UpdateNormalOrderDTO(
                        status=prev_status
                    ))
                
                raise 
        
        with UnitOfWork(self.db_manager) as uow:
            #Here i need to reconcile on on order status change
            self.db.normal_order.update_normal_order_by_id(
                id=order.id,
                data=UpdateNormalOrderDTO(
                    status=OrderStatus.CANCELED,
                    completed_at=Clock.now(),
                    completed_session_id=trade_position.session_id
                ))


    def cancel_discretionary_request(
        self,
        request:CancelDiscretionaryOrderRequest,
        trade_position_id:int,
        action_id:int
    ):
        with UnitOfWork(self.db_manager) as uow:
            order = self.db.discretionary_order_request.get_discretionary_order_request_by_id_for_update(
                id=request.id, uow=uow
            )
            trade_position = self.db.trade_position.get_trade_position_by_id(
                id=trade_position_id, uow=uow
            )
            watchlist = self.db.watch_list.get_watch_list_by_id_for_update(
                id=trade_position.watch_list_id, uow=uow
            )

            if order.status!=DiscretionaryRequestStatus.PENDING:
                raise OrderAlreadyExecuted(
                            "Order Executor",
                            "Cannot Cancel the order: this order is already fully executed."
                        )

            self.db.discretionary_order_request.update_discretionary_order_request_by_id(
                id=request.id,
                data=UpdateDiscretionaryOrderRequestDTO(
                    status=DiscretionaryRequestStatus.CANCELED,
                    completed_at=Clock.now(),
                    completed_session_id=trade_position.session_id,
                    last_action_id=action_id
                    ),
                uow=uow
            )

        return None
    

    def cancel_trigger(
        self,
        request:CancelTrigger,
        trade_position_id:int,
        action_id:int
    ):
        with UnitOfWork(self.db_manager) as uow:
            trade_position=self.db.trade_position.get_trade_position_by_id(id=trade_position_id,uow=uow)
            trigger = self.db.trigger.get_trigger_by_id_for_update(
                id=request.id, 
                uow=uow
            )

            if trigger.status not in(OrderStatus.TRANSIT,OrderStatus.PENDING,OrderStatus.PARTIAL_FILLED):
                raise OrderAlreadyExecuted(
                    "Order Executor",
                    "Cannot Cancel the Trigger: this Trigger is already fully executed."
                )
            
            prev_status=trigger.status

            
            self.db.normal_order.update_normal_order_by_id(
                id=trigger.id,
                data=UpdateNormalOrderDTO(
                    status=OrderStatus.CANCEL_REQUESTED,
                    last_action_id=action_id
                ))
            
        try:
            if trigger.broker_transaction_id is not None:
                self.broker.cancel_trigger_by_id(request=BrokerCancelTriggerRequest(trigger_id=trigger.id))
        except Exception as e:
            self.db.trigger.update_trigger_by_id(
                id=trigger.id,
                data=UpdateTriggerDTO(
                    status=prev_status
                ))
            
            raise 

        with UnitOfWork(self.db_manager) as uow:

            self.db.trigger.update_trigger_by_id(
                id=trigger.id,
                data=UpdateTriggerDTO(
                    status=OrderStatus.CANCELED,
                    completed_at=Clock.now(),
                    completed_session_id=trade_position.session_id
                ))
            
        return None
    
            # update_data = UpdateTriggerDTO(
            #     status=OrderStatus.CANCELED,
            #     completed_at=Clock.now(),
            #     completed_session_id=trade_position.session_id,
            #     last_action_id=action_id
            # )

            # self.db.trigger.update_trigger_by_id(
            #     id=request.id, data=update_data, uow=uow
            # )



            # if order.side == Side.BUY:
            #     if order.intent == Intent.MANAGE:
            #         watchlist.addon_positions_open -= 1

            #     update_data = UpdateWatchListDTO(
            #         addon_positions_open=watchlist.addon_positions_open
            #     )

            #     self.db.watch_list.update_watch_list_by_id_for_update(
            #         id=trade_position.watch_list_id, data=update_data, uow=uow
            #     )

   

            



            

            # if order.side == Side.BUY:
            #     if order.intent == Intent.ENTER:
            #         watchlist.trade_positions_filled -= 1
            #     else:
            #         watchlist.addon_positions_filled -= 1
            #         watchlist.addon_positions_open -= 1

            #     update_data = UpdateWatchListDTO(
            #         trade_positions_filled=watchlist.trade_positions_filled,
            #         addon_positions_filled=watchlist.addon_positions_filled,
            #         addon_positions_open=watchlist.addon_positions_open
            #     )

            #     self.db.watch_list.update_watch_list_by_id_for_update(
            #         id=trade_position.watch_list_id, data=update_data, uow=uow
            #     )

            # self.db.normal_order.update_normal_order_by_id(
            #     id=request.id,
            #     data=UpdateNormalOrderDTO(status=OrderStatus.CANCELED,completed_at=Clock.now(),completed_session_id=trade_position.session_id),
            #     uow=uow
            # )








    def place_discretionary_buy_order(
        self,
        action:ActionRecord
    ):
        """Send actual broker order for a previously planned discretionary request."""
        request=action.request
        trade_position_id=action.trade_position_id

        with UnitOfWork(self.db_manager) as uow:

            trade_position = self.db.trade_position.get_trade_position_by_id(trade_position_id, uow)
            watch_item = self.db.watch_item.get_watch_item_by_id(trade_position.watch_item_id, uow)
            watch_list = self.db.watch_list.get_watch_list_by_id_for_update(trade_position.watch_list_id, uow)

            # self.reservation_manager.use_capital(capital=cost,trade_position_id=trade_position_id,uow=uow)

     
            quantity,cost = self.position_calculator.calculate_position_size_for_buy(trade_position_id, request)

            response = self.broker.place_order(
                symbol=watch_item.symbol,
                exchange=watch_item.exchange,
                segment=watch_item.segment,
                quantity=quantity,
                side=request.side,
                order_type=request.order_type,
                limit_price=request.limit_price,
                stop_price=request.stop_price,
            )

            order = NormalOrder(
                trade_position_id=trade_position_id,
                broker_transaction_id=response.id,
                side=request.side,
                quantity=quantity,
                order_type=request.order_type,
                limit_price=request.limit_price,
                stop_price=request.stop_price,
                intent=request.intent,
                capital_allocated=cost,

                created_at=trade_position.session_id
            )
            order.id = self.db.normal_order.create_normal_order(order, uow)



        return order



    
    def update_normal_request(self, trade_position_id: int, request: UpdateNormalOrder):
        """Update a pending BUY normal order."""
        with UnitOfWork(self.db_manager) as uow:

            order = self.db.normal_order.get_normal_order_by_id_for_update(
                id=request.id, uow=uow
            )

            if order.status != OrderStatus.PENDING:
                raise OrderAlreadyExecuted(
                    "Order Executor",
                    "Cannot update order: this order is already fully executed."
                )
            
            if(order.side==Side.BUY):

                # Recalculate position size
                quantity = self.position_calculator.calculate_position_size_for_updated_buy(
                    trade_position_id=trade_position_id,
                    request=request
                )

            else:
                # Recalculate position size for updated order
                quantity = self.position_calculator.calculate_position_size_for_updated_sell(
                    trade_position_id=trade_position_id,
                    request=request
                )


            # Modify order in broker system
            self.broker.modify_order_by_id(
                order_id=order.broker_transaction_id,
                quantity=quantity,
                order_type=request.order_type,
                limit_price=request.limit_price,
                stop_price=request.stop_price
            )

            # Update local order object
            order.order_type = request.order_type
            order.limit_price = request.limit_price
            order.stop_price = request.stop_price
            order.quantity=quantity

            # Update DB
            update_data = UpdateNormalOrderDTO(
                order_type=request.order_type,
                limit_price=request.limit_price,
                stop_price=request.stop_price
            )

            self.db.normal_order.update_normal_order_by_id(
                id=request.id, data=update_data, uow=uow
            )

            return order


    # ----------------------------------------------------------------------


    def update_discretionary_request(self, trade_position_id: int, request: UpdateDiscretionaryOrderRequest):
        """Update a pending discretionary order request (EXIT/TP/ENTER/MANAGE)."""
        with UnitOfWork(self.db_manager) as uow:

            order = self.db.discretionary_order_request.get_discretionary_order_request_by_id_for_update(
                id=request.id, uow=uow
            )

            if order.status != OrderStatus.PENDING:
                raise OrderAlreadyExecuted(
                    "Order Executor",
                    "Cannot update order: this discretionary order request is already executed."
                )

            # Only instruction is updatable
            update_data = UpdateDiscretionaryOrderRequestDTO(
                instruction=request.instruction
            )

            self.db.discretionary_order_request.update_discretionary_order_request_by_id(
                id=request.id, data=update_data, uow=uow
            )

            return order
    








    def update_trigger(self, trade_position_id: int, request: UpdateTrigger):
        with UnitOfWork(self.db_manager) as uow:
            trigger = self.db.trigger.get_trigger_by_id_for_update(
                id=request.id, uow=uow
            )

            if trigger.status != OrderStatus.PENDING:
                raise OrderAlreadyExecuted(
                    "Order Executor",
                    "Cannot update trigger: this trigger is already fully executed."
                )

            if trigger.broker_transaction_id is not None:
                self.broker.modify_trigger_by_id(
                    trigger_id=trigger.broker_transaction_id,
                    stop_loss=request.stop_loss,
                    take_profit=request.take_profit
                )

            trigger.stop_loss = request.stop_loss
            trigger.take_profit = request.take_profit

            update_data = UpdateTriggerDTO(
                stop_loss=request.stop_loss,
                take_profit=request.take_profit
            )

            self.db.trigger.update_trigger_by_id(
                id=request.id, data=update_data, uow=uow
            )

        return trigger




    





