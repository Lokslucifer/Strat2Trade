from broker.interface import BrokerInterface
import os
import webbrowser
from fyers_apiv3 import fyersModel
from utils.auth_listener import run_auth_listener
from typing import Dict, Optional, Literal, Any,List
from enum import Enum
from dtos.broker.response import BrokerFundInfo,BrokerHoldingInfo,BrokerOrderInfo,BrokerOCOTriggerInfo,BrokerActionResponse
from dtos.broker.request import BrokerPlaceOrderRequest,BrokerPlaceOCOTriggerRequest,BrokerModifyOrderRequest,BrokerModifyOCOTriggerRequest,BrokerCancelOrderRequest,BrokerCancelTriggerRequest
from constants.order import OrderStatus,OrderValidity,Side,OrderType
from constants.market import Segment,Exchange
from datetime import datetime

from errors.errors import *
from constants.config import EnvKeys
from constants.external import ExternalSource
from errors.mapper.broker.fyers import map_status_to_error
from errors.handler import handle_external_retryable_error

from broker.fyers.mapper import FyersAction,FyersOrderValidity,FyersEnumMapper

from config import CONFIG
from utils.logger import logger
from utils import to_major,to_minor,apply_ceil_policy,apply_floor_policy


class FyersBrokerAdapter(BrokerInterface):
    """Implementation of the Broker interface for the Fyers trading platform, optimized for LLM tool calling."""

    def __init__(self,product_type: str = "CNC"):
        """Initialize the FyersBroker with authentication.

        Args:
            product_type (str): The product type for orders (e.g., 'CNC', 'INTRADAY'). Defaults to 'CNC'.

        Returns:
            None or Dict[str, Any]: Returns None on success or a dictionary with:
                - 'status' (str): 'error'.
                - 'message' (str): Error description.
                - 'retryable' (bool): Whether the operation can be retried.

        Example:
            >>> broker = FyersBroker(product_type='CNC')
        """
        self.mapper=FyersEnumMapper()
        self.source=f"{ExternalSource.BROKER}-Fyers"
        self.margin_slippage=0.025
 
        self.product_type=product_type
        self.authenticate() 

        trigger_config=CONFIG["trigger_config"]
        self.trigger_slippage=trigger_config["trigger_slippage"]

#Authenticator
    def authenticate(self):
        # Fetch environment variables
        try:
            redirect_url = os.environ[EnvKeys.FYERS_REDIRECT_URL]
            port_num = os.environ[EnvKeys.FYERS_REDIRECT_PORT]
            client_id = os.environ[EnvKeys.FYERS_CLIENTID]
            secret_key = os.environ[EnvKeys.FYERS_SECRETKEY]
        except KeyError as e:
            raise ConfigurationError("Environment variable missing", f"{e.args[0]} not found") from e

        # Convert port number to int
        try:
            port_num = int(port_num)
        except ValueError as e:
            raise ConfigurationError(f"Invalid environment setup: {EnvKeys.FYERS_REDIRECT_PORT}", f"Value '{port_num}' is not an integer") from e

        redirect_uri = f"http://{redirect_url}:{port_num}/"
        grant_type = "authorization_code"
        response_type = "code"
        state = "sample"

        # Initialize session and open login URL
        try:
            appSession = fyersModel.SessionModel(
                client_id=client_id,
                redirect_uri=redirect_uri,
                response_type=response_type,
                state=state,
                secret_key=secret_key,
                grant_type=grant_type
            )
            generateTokenUrl = appSession.generate_authcode()
            webbrowser.open(generateTokenUrl, new=1)
        except Exception as e:
            raise ExternalCrashError(source=self.source,base_message="Fyers Session Initialization",
                                    message=f"Failed to initialize Fyers session or open login URL: {str(e)}") from e

        # Capture auth code from listener
        try:
            auth_code = run_auth_listener(redirect_url, port_num, "auth_code")
            if not auth_code:
                raise InternalCrashError(f"{self.source}:AuthListener", "Failed to obtain auth code from listener")
        except Exception as e:
            raise InternalCrashError(f"{self.source}:AuthListener", f"Listener error: {str(e)}") from e

        # Generate access token and initialize FyersModel
        try:
            appSession.set_token(auth_code)
            response = appSession.generate_token()
            if "access_token" not in response:
                raise ExternalCrashError(source=self.source,base_message="AuthGenerator",
                                    message=f"Failed to generate access token: {response.get('message', 'Unknown error')}")
            
            self.access_token = response["access_token"]

            self.fyers = fyersModel.FyersModel(
                token=self.access_token,
                is_async=False,
                client_id=client_id,
                log_path=os.environ.get(EnvKeys.FYERS_BROKER_LOG_PATH, "")
            )
        except Exception as e:
            raise ExternalCrashError(source=self.source,base_message="Fyers Token Generation",
                                    message=f"Failed during access token generation or FyersModel initialization: {str(e)}") from e



#Fund Fetcher
    @handle_external_retryable_error
    def get_funds(self)->BrokerFundInfo:
        response = self.fyers.funds()  # external API call
        code = response.get("code", 0)
        success= response.get("s","error")

        if success=="ok":
            fund_info = self._extract_fund_info_from_response(response=response)
            return fund_info
        
        error_message = response.get("message", "Unknown error from broker API")
        map_status_to_error(status_code=code,base_message="Error in Getting Funds",message=error_message)

    def _extract_fund_info_from_response(self, response)->BrokerFundInfo:
        try:
            fund_limits = {item["title"]: item["equityAmount"] for item in response["fund_limit"]}
            available_balance =to_minor(fund_limits["Available Balance"])
            reserved_balance = to_minor(fund_limits["Utilized Amount"])
            receivable_balance = to_minor(fund_limits["Receivables"])

            return BrokerFundInfo(
                available_balance=available_balance,
                reserved_balance=reserved_balance,
                receivable_balance=receivable_balance
            )

        except KeyError as e:
            raise ExternalResponseSchemaInvalidError(self.source,"Fund Response",f"Response Parsing Error:{e}")

    

#Holding Fetcher
    @handle_external_retryable_error
    def get_holdings_info_by_symbol_segment_exchange(self, symbol: str, segment: Segment, exchange: Exchange) -> Optional[BrokerHoldingInfo]:

        holding_response = self._get_holdings()
        position_response = self._get_positions()
        order_book_response = self._get_orderbook()


        holding_dto = self._extract_holding_info_from_response(holding_response, symbol, segment, exchange)
        position_dto = self._extract_position_info_from_response(position_response, symbol, segment, exchange)
        sell_quantity = self._extract_pending_sell_quantity(order_book_response, symbol, segment, exchange)
        
        result_dto=None

        # Merging Outdated Holding and Current Position
        if holding_dto and position_dto:
            if position_dto.quantity > 0:
                total_qty = holding_dto.quantity + position_dto.quantity
                holding_dto.avg_entry_price = (
                    (holding_dto.avg_entry_price * holding_dto.quantity) +
                    (position_dto.avg_entry_price * position_dto.quantity)
                ) / total_qty
                holding_dto.quantity = total_qty
            else:
                holding_dto.quantity += position_dto.quantity

            holding_dto.market_price = position_dto.market_price
            holding_dto.pnl = (holding_dto.market_price - holding_dto.avg_entry_price) * holding_dto.quantity

            result_dto=holding_dto

        else:
            result_dto = holding_dto or position_dto

        if result_dto:
            result_dto.quantity -= sell_quantity
            result_dto.avg_entry_price=apply_floor_policy(result_dto.avg_entry_price)

            
        return result_dto
    
    def _get_holdings(self):
        response=self.fyers.holdings()
        code = response.get("code", 0)
        success= response.get("s", "error")

        if success=="ok":
            return response
            
        error_message = response.get("message", "Unknown error from broker API")
        map_status_to_error(status_code=code,base_message="Error in Getting Holdings",message=error_message)

    def _get_positions(self):
        response=self.fyers.positions()
        code = response.get("code", 0)
        success= response.get("s", "error")

        if success=="ok":
            return response
  
        error_message = response.get("message", "Unknown error from broker API")
        map_status_to_error(source=ExternalSource.BROKER,status_code=code,base_message="Error in Getting Positions",message=error_message)

    def _get_orderbook(self):
        response=self.fyers.orderbook()
        code = response.get("code", 0)
        success= response.get("s", "error")

        if success=="ok":
            return response

        error_message = response.get("message", "Unknown error from broker API")
        map_status_to_error(status_code=code,base_message="Error in Getting Order Book",message=error_message)
    
    def _extract_position_info_from_response(
        self,response: dict, 
        symbol: str, segment: Segment, exchange: Exchange
        ) -> Optional[BrokerHoldingInfo]:
         # --- Extract position ---
        try:
            key = f"{exchange}:{symbol}-{segment}"
            for item in response.get("netPositions", []):
                if item["symbol"] == key and item["productType"] == self.product_type:
                    position_dto = BrokerHoldingInfo(
                        symbol=symbol,
                        segment=segment,
                        exchange=exchange,
                        quantity=item["qty"],
                        avg_entry_price=to_minor(item["netAvg"]),
                        market_price=to_minor(item["ltp"]),
                        pnl=item["pl"]
                    )
                    if(item["side"] == FyersAction.SELL.value):
                        position_dto.quantity*=-1

                    return position_dto
            return None
        except Exception as e:
            raise ExternalResponseSchemaInvalidError(self.source, "Position response", f"Response Parsing Error: {e}")
        
    def _extract_holding_info_from_response(
            self, response: dict,
            symbol: str, segment: Segment, exchange: Exchange
        ) -> Optional[BrokerHoldingInfo]:
        try:
            key = f"{exchange.value}:{symbol}-{segment.value}"
            holding_dto = None
     
            # --- Extract holding ---
            for item in response.get("holdings", []):
                if item["symbol"] == key:
                    holding_dto = BrokerHoldingInfo(
                        symbol=symbol,
                        segment=segment,
                        exchange=exchange,
                        quantity=item["quantity"],
                        avg_entry_price=to_minor(item["costPrice"]),
                        market_price=to_minor(item["marketVal"]),
                        pnl=item["pl"]
                    )
                    break

            return holding_dto

        except Exception as e:
            raise ExternalResponseSchemaInvalidError(self.source, "Holding or Position response", f"Response Parsing Error: {e}")
        
    def _extract_pending_sell_quantity(self, response:dict, symbol: str, segment: Segment, exchange: Exchange) -> int:
        try:
            orders=self._extract_orders_from_response(response=response)
            sell_quantity = 0
            for order in orders:
                if (
                    order.symbol ==symbol and
                    order.segment==segment and
                    order.exchange==exchange and
                    order.side == Side.SELL.value and
                    order.status in [OrderStatus.PENDING, OrderStatus.TRANSIT]
                ):
                    sell_quantity += order.quantity

            return sell_quantity

        except Exception as e:
            raise ExternalResponseSchemaInvalidError(
                self.source,
                "Order Book response",
                f"Response Parsing Error: {e}"
            )



    def _parse_instrument(self,instrument: str):
        """
        Parse an instrument string like "NSE:SBIN-EQ" and return exchange, symbol, segment.
        
        Returns:
            tuple: (exchange, symbol, segment)
        """
        try:
            exchange, symbol_segment = instrument.split(":")
            symbol, segment = symbol_segment.split("-")
            return exchange, symbol, segment
        except ValueError as e:
            raise ExternalCrashError(self.source,"Instructment (in get order/trigger request)",f"Response Parsing Error:{e}")
        
#Retrieving Info handling here
    @handle_external_retryable_error
    def get_order_info_by_id(self, order_id: str) ->BrokerOrderInfo:

        response = self.fyers.orderbook(data={"id":order_id}) # external API call
        code = response.get("code", 0)
        success= response.get("s", "error")

        if success=="ok":
            orders = self._extract_orders_from_response(response=response)
            if not orders:
                raise ExternalNotFoundError(ExternalSource.BROKER,"Get Order Info By Id-Fyers","Order Not Found")

            
            return orders[0]
            
        error_message = response.get("message", "Unknown error from broker API")
        map_status_to_error(status_code=code,base_message="Error in Getting Order Info",message=error_message)
    
    @handle_external_retryable_error
    def get_order_info_by_client_order_id(self, client_order_id: str) ->BrokerOrderInfo:

        response = self.fyers.orderbook() # external API call
        code = response.get("code", 0)
        success= response.get("s", "error")

        if success=="ok":
            orders = self._extract_orders_from_response(response=response)
            for order in orders:
                if(order.client_order_id==client_order_id):
                    return order
          
            raise ExternalNotFoundError(ExternalSource.BROKER,"Get Order Info By Client Order Id-Fyers","Order Not Found")
            

            
        error_message = response.get("message", "Unknown error from broker API")
        map_status_to_error(status_code=code,base_message="Error in Getting Order Info",message=error_message)



    def _extract_orders_from_response(
        self,
        response: dict
    ) -> List[BrokerOrderInfo]:
        """
        STRICT schema validation.
        Any external schema change MUST crash and alert admin.
        """

        orders: List[BrokerOrderInfo] = []

        try:
            order_book=response["orderBook"]

            if not isinstance(order_book, list):
                raise TypeError("orderBook must be a list")

            for order_info in order_book:

                # ---- Mandatory fields (no defaults) ----
                product_type = order_info["productType"]
                if product_type != self.product_type:
                    continue

                order_id = order_info["id"]
                quantity = order_info["qty"]
                remaining_quantity = order_info["remainingQuantity"]
                symbol_raw = order_info["symbol"]

                limit_price = to_minor(order_info["limitPrice"])
                stop_price =to_minor(order_info["stopPrice"])
                traded_price = to_minor(order_info["tradedPrice"])

                order_type_raw = order_info["type"]
                order_status_raw = order_info["status"]
                side_raw = order_info["side"]
                validity_raw = order_info["orderValidity"]

                order_datetime_raw = order_info["orderDateTime"]
                order_tag = order_info["orderTag"]

                # ---- Hard assumptions ----
                if not isinstance(order_tag, str) or ":" not in order_tag:
                    raise ValueError(f"Invalid orderTag format: {order_tag}")

                client_order_id = order_tag.split(":", 1)[1]

                created_at = datetime.strptime(
                    order_datetime_raw,
                    "%d-%b-%Y %H:%M:%S"
                )

                exchange, symbol, segment = self._parse_instrument(symbol_raw)

                # ---- Enum mappings (must raise on unknown) ----
                order_type = self.mapper._order_type_mapping(order_type_raw)
                order_status = self.mapper._order_status_mapping(order_status=order_status_raw,remaining_quantity=remaining_quantity)
                side = self.mapper._order_side_mapping(side_raw)
                order_validity = self.mapper._order_validity_mapping(validity_raw)
                exchange = self.mapper._exchange_mapping(exchange)
                segment = self.mapper._segment_mapping(segment)

                orders.append(
                    BrokerOrderInfo(
                        order_id=order_id,
                        client_order_id=client_order_id,
                        symbol=symbol,
                        segment=segment,
                        exchange=exchange,
                        order_type=order_type,
                        side=side,
                        quantity=quantity,
                        remaining_quantity=remaining_quantity,
                        status=order_status,
                        created_at=created_at,
                        validity=order_validity,
                        stop_price=stop_price if stop_price != 0 else None,
                        limit_price=limit_price if limit_price != 0 else None,
                        avg_traded_price=traded_price if traded_price != 0 else None,
                    )
                )

            return orders

        except Exception as e:
            raise ExternalResponseSchemaInvalidError(
                self.source,
                "Order Book Response",
                f"Schema violation detected: {e}"
            )




    @handle_external_retryable_error
    def get_oco_trigger_info_by_id(self, trigger_id: str) ->BrokerOCOTriggerInfo:

        response = self.fyers.gtt_orderbook(data={"id":trigger_id}) # external API call
        code = response.get("code", 0)
        success= response.get("s", "error")

        if success=="ok":
            triggers = self._extract_oco_triggers_from_response(response=response)
            if not triggers:
                raise ExternalNotFoundError(ExternalSource.BROKER,"Get Trigger Info By Id-Fyers","Trigger Not Found")
            
            return triggers[0]
         
            
        error_message = response.get("message", "Unknown error from broker API")
        map_status_to_error(status_code=code,base_message="Error in Getting Order Info",message=error_message)

    def _extract_oco_triggers_from_response(
        self, 
        response: dict
    ) -> BrokerOCOTriggerInfo:
        """
        Extract a single holding info record from the broker's holdings response.
        """
        triggers:List[BrokerOCOTriggerInfo]=[]
        try:
            order_book=response["orderBook"]

            if not isinstance(order_book, list):
                raise TypeError("orderBook must be a list")

            for trigger_info in order_book:
       
                trigger_id=trigger_info["id"]
                quantity=trigger_info["qty"]

                trigger_price=None
                stop_loss=trigger_info.get('price2_trigger',None)
                take_profit=trigger_info['price_trigger']
                if stop_loss is None or take_profit is None:
                    continue

                stop_loss=to_minor(stop_loss)
                take_profit=to_minor(take_profit)


                order_status=self.mapper._order_status_mapping(order_status=trigger_info["ord_status"],remaining_quantity=quantity)
                exchange,symbol,segment=self._parse_instrument(instrument=trigger_info["symbol"])
                exchange=self.mapper._exchange_mapping(exchange=exchange)
                segment=self.mapper._segment_mapping(segment=segment)
                created_at= datetime.strptime(trigger_info["create_time"], "%d-%b-%Y %H:%M:%S")
                side=self.mapper._order_side_mapping(FyersAction.SELL)
                order_validity=self.mapper._order_validity_mapping(FyersOrderValidity.GTT)
                trigger= BrokerOCOTriggerInfo(trigger_id=trigger_id,symbol=symbol,segment=segment,side=side,quantity=quantity,status=order_status,created_at=created_at,validity=order_validity,stop_loss=stop_loss,take_profit=take_profit)

                if(trigger.status==OrderStatus.EXECUTED):
                    order_book_response=self._get_orderbook()
                    order_id=self._find_execution_order_id_by_trigger(order_book_response,trigger_info)
                    trigger.order_id=order_id
                
                triggers.append(trigger)

        except Exception as e:
            raise ExternalResponseSchemaInvalidError(self.source,"Order Info Response",f"Response Parsing Error:{e}")

    def _find_execution_order_id_by_trigger(self,response:dict,trigger_info:BrokerOCOTriggerInfo)->Optional[str]:
        try:

            segment=trigger_info.segment.value
            exchange=trigger_info.exchange.value
            symbol=trigger_info.symbol

            orders=self._extract_orders_from_response(response=response)

            for order in orders:
                
                if (
                    order.symbol==symbol and
                    order.exchange==exchange and
                    order.segment==segment and 
              
                    order.side == trigger_info.side and

                    order.status in [OrderStatus.PENDING,OrderStatus.TRANSIT] and
                    order.quantity==trigger_info.quantity and
                    order.order_type==OrderType.LIMIT
                ):
                    return order.order_id

            return None

        except Exception as e:
            raise ExternalResponseSchemaInvalidError(
                self.source,
                "Order Book response",
                f"Response Parsing Error: {e}"
            )

        # client_order_id:str,
        # symbol: str,
        # exchange: Exchange,
        # segment: Segment,
        # quantity: int,
        # side: Side,
        # order_type: OrderType,
        # validity: OrderValidity,
        # limit_price: Optional[int] = None,
        # stop_price: Optional[int] = None

#Placement Request Handling
    @handle_external_retryable_error
    def place_order(
        self,
        request:BrokerPlaceOrderRequest

    ) -> BrokerActionResponse:
        """
        Place a new order with the broker.

        Returns:
            ResponseDTO containing BrokerActionResponse with order_id if successful, else error info.

        raises:
         InvalidInputError
         External Non crash error
         external crash error
         Internal error
         
         Reduntant Validation:
        # OrderInputValidator.validate_order_inputs("Placement",order_type=order_type,quantity=quantity,stop_price=stop_price,limit_price=limit_price)
        """
  
 


        # 2️⃣ Convert enums to broker codes
        req = self._build_place_order_request(
            client_order_id=request.client_order_id,
            symbol=request.symbol,
            exchange=request.exchange,
            segment=request.segment,
            side=request.side,
            order_type=request.order_type,
            validity=request.validity,
            quantity=request.quantity,
            limit_price=request.limit_price,
            stop_price=request.stop_price
        )
        print(req)

        # 3️⃣ Call broker API
        response = self.fyers.place_order(req)
        code = response.get("code", 0)
        success= response.get("s", "error")

        if success=="ok":
            return BrokerActionResponse(id=str(response.get("id", "")))
        
        error_message = response.get("message", "Unknown error from broker API")
        map_status_to_error(status_code=code,base_message="Error in Placing Order",message=error_message)

    def _build_place_order_request(
        self,
        client_order_id:str,
        symbol: str,
        exchange: Exchange,
        segment: Segment,
        side: Side,
        order_type: OrderType,
        validity: OrderValidity,
        quantity: int,
        limit_price: Optional[int],
        stop_price: Optional[int]
    ) -> dict:
        """
        Build the request payload for the broker API.
        """
        return {
            "symbol": f"{self.mapper._exchange_reverse_mapping(exchange)}:{symbol}-{self.mapper._segment_reverse_mapping(segment)}",
            "side": self.mapper._order_side_reverse_mapping(side),
            "type": self.mapper._order_type_reverse_mapping(order_type),
            "limitPrice": to_major(limit_price) if limit_price is not None else 0,
            "stopPrice": to_major(stop_price) if stop_price is not None else 0,
            "validity": self.mapper._order_validity_reverse_mapping(validity),
            "qty": quantity,
            "productType": self.product_type,
            "orderTag":client_order_id
        }
    


    @handle_external_retryable_error
    def place_oco_trigger(
        self,
        request:BrokerPlaceOCOTriggerRequest
    ) -> BrokerActionResponse:
        """
        Place a new order with the broker.
        #Support 3 triggers, 1)Only stploss(GTT) 2)Only takeprofit(GTT) 3)Both stploss and take profit(OCO)

        Returns:
            ResponseDTO containing BrokerActionResponse with order_id if successful, else error info.
        
        Reduntant Validator:
        # 1️⃣ Validate input
        OrderInputValidator.validate_trigger_inputs("Placement",stop_loss=stop_loss,take_profit=take_profit,quantity=quantity)
        if quantity <= 0:
            raise ValueError("Trigger Placement: Quantity must be greater than 0")
        """

        # 2️⃣ Convert enums to broker codes
        req = self._build_place_trigger_request(
            symbol=request.symbol,
            exchange=request.exchange,
            segment=request.segment,
            side=request.side,
            quantity=request.quantity,
            stop_loss=request.stop_loss,
            take_profit=request.take_profit
        )

        # 3️⃣ Call broker API
        response = self.fyers.place_gtt_order(data=req)
        code = response.get("code", 0)
        success= response.get("s", "error")

        if success=="ok":
            return BrokerActionResponse(id=str(response.get("id", "")))
        
        error_message = response.get("message", "Unknown error from broker API")
        map_status_to_error(status_code=code,base_message="Error in Placing Trigger",message=error_message)
    
    def _build_place_trigger_request(
        self,
        symbol: str,
        exchange: Exchange,
        segment: Segment,
        side: Side,
        quantity: int,
        stop_loss: Optional[int],
        take_profit: Optional[int],
        trigger_price: Optional[int]
    ) -> dict:

        request = {
            "symbol": f"{self.mapper._exchange_reverse_mapping(exchange)}:{symbol}-{self.mapper._segment_reverse_mapping(segment)}",
            "side": self.mapper._order_side_reverse_mapping(side),
            "productType": self.product_type
        }

        def adjust_limit_price(price: int) -> float:
            adjusted = price * (1 - self.trigger_slippage)
            if side == Side.BUY:
                return to_major(apply_ceil_policy(adjusted))
            else:
                return to_major(apply_floor_policy(adjusted))

        # -------- OCO (TP + SL) --------
        if stop_loss is not None and take_profit is not None:
            request["orderInfo"] = {
                "leg1": {  # Take Profit
                    "price": adjust_limit_price(take_profit),
                    "triggerPrice": to_major(take_profit),
                    "qty": quantity
                },
                "leg2": {  # Stop Loss
                    "price": adjust_limit_price(stop_loss),
                    "triggerPrice": to_major(stop_loss),
                    "qty": quantity
                }
            }
            return request

        # -------- Single Trigger (GTT / SL) --------
        if trigger_price is not None:
            request["orderInfo"] = {
                "leg1": {
                    "price": adjust_limit_price(trigger_price),
                    "triggerPrice": to_major(trigger_price),
                    "qty": quantity
                }
            }
            return request

        raise InternalInvalidInputError("Broker:Fyers-Place Trigger request","Either trigger_price or both stop_loss and take_profit must be provided")



#Modify Request Handling
    @handle_external_retryable_error
    def modify_order_by_id(
        self,
        request:BrokerModifyOrderRequest
        # order_id: str,
        # order_type:type,
        # quantity: Optional[int] = None,
        # limit_price: Optional[int] = None,
        # stop_price: Optional[int] = None
    ) -> BrokerActionResponse:
        """
        Place a new order with the broker.

        Returns:
            ResponseDTO containing BrokerActionResponse with order_id if successful, else error info.
        
        Reduntant Validation:
                # 1️⃣ Validate input
        OrderInputValidator.validate_order_inputs("Modification",order_type=order_type,quantity=quantity,stop_price=stop_price,limit_price=limit_price)
        """
    


        # 2️⃣ Convert enums to broker codes
        req = self._build_modify_order_request(
            order_id=request.order_id,
            order_type=request.order_type,
            quantity=request.quantity,
            limit_price=request.limit_price,
            stop_price=request.stop_price
        )

        # 3️⃣ Call broker API
        response = self.fyers.modify_order(data=req)
        code=response.get("code",0)
        success= response.get("s", "error")

        if success=="ok":
            return BrokerActionResponse(id=str(response.get("id", "")))
        
        error_message = response.get("message", "Unknown error from broker API")
        map_status_to_error(status_code=code,base_message="Error in Modifying Order",message=error_message)

    def _build_modify_order_request(
        self,
        order_id: str,
        order_type:type,
        quantity: Optional[int] = None,
        limit_price: Optional[int] = None,
        stop_price: Optional[int] = None
    ) -> dict:
        """
        Build the request payload for the broker API.
        """
        request={
            "id":order_id,
            "type":self.mapper._order_type_reverse_mapping(order_type),

        }
        if quantity is not None:
            request["qty"]=quantity
        if limit_price is not None:
            request["limitPrice"]=to_major(limit_price)
        if stop_price is not None:
            request["stopPrice"]=to_major(stop_price)

        return request
    


    @handle_external_retryable_error
    def modify_trigger_by_id(
        self,
        request:BrokerModifyOCOTriggerRequest
        # trigger_id: str,
        # quantity:int,
        # stop_loss:Optional[int],
        # take_profit:Optional[int]
    ) -> BrokerActionResponse:
        """
        Place a new order with the broker.

        Returns:
            ResponseDTO containing BrokerActionResponse with order_id if successful, else error info.

        Reduntant Validation:
            # 1️⃣ Validate input
            OrderInputValidator.validate_trigger_inputs("Placement",stop_loss=stop_loss,take_profit=take_profit,quantity=quantity)
            if stop_loss is None and take_profit is None:
            raise InternalInvalidInputError(
                "Invalid Request",
                "Either stop_loss or take_profit must be provided"
            )
        """

        trigger=self.get_oco_trigger_info_by_id(trigger_id=request.trigger_id)

        


        # 2️⃣ Convert enums to broker codes
        req = self._build_modify_trigger_request(
            trigger_id=request.trigger_id,
            side=trigger.side,
            quantity=request.quantity,
            stop_loss=request.stop_loss,
            take_profit=request.take_profit
    
        )

        # 3️⃣ Call broker API
        response = self.fyers.modify_gtt_order(data=req)
        code=response.get("code",0)
        success= response.get("s", "error")

        if success=="ok":
            return BrokerActionResponse(id=str(response.get("id", "")))
        
        error_message = response.get("message", "Unknown error from broker API")
        map_status_to_error(status_code=code,base_message="Error in Modifying Trigger",message=error_message)
       
    def _build_modify_trigger_request(
        self,
        trigger_id: str,
        side:Side,
        quantity: int,
        stop_loss: Optional[int],
        take_profit: Optional[int],
        trigger_price:Optional[int]
    ) -> dict:
        """
        Build the request payload for the broker API.
        """

        request={
            "id":trigger_id
            }
        
        
        def adjust_limit_price(price: int) -> float:
            adjusted = price * (1 - self.trigger_slippage)
            if side == Side.BUY:
                return to_major(apply_ceil_policy(adjusted))
            else:
                return to_major(apply_floor_policy(adjusted))

        # -------- OCO (TP + SL) --------
        if stop_loss is not None and take_profit is not None:
            request["orderInfo"] = {
                "leg1": {  # Take Profit
                    "price": adjust_limit_price(take_profit),
                    "triggerPrice": to_major(take_profit),
                    "qty": quantity
                },
                "leg2": {  # Stop Loss
                    "price": adjust_limit_price(stop_loss),
                    "triggerPrice": to_major(stop_loss),
                    "qty": quantity
                }
            }
            return request

        # -------- Single Trigger (GTT / SL) --------
        if trigger_price is not None:
            request["orderInfo"] = {
                "leg1": {
                    "price": adjust_limit_price(trigger_price),
                    "triggerPrice": to_major(trigger_price),
                    "qty": quantity
                }
            }
            return request

        raise InternalInvalidInputError("Broker:Fyers-Modify Trigger request","Either trigger_price or both stop_loss and take_profit must be provided")

    
    
# Cancellation Request Handling      
    @handle_external_retryable_error
    def cancel_order_by_id(self,request:BrokerCancelOrderRequest) -> BrokerActionResponse:
        """Cancel an existing order.
        """

        # 3️⃣ Call broker API
        response = self.fyers.cancel_order(data={"id":request.order_id})
        code=response.get("code",0)
        success= response.get("s", "error")

        if success=="ok":
            return BrokerActionResponse(id=str(response.get("id", "")))
        
        error_message = response.get("message", "Unknown error from broker API")
        map_status_to_error(status_code=code,base_message="Error in Cancelling Order",message=error_message)
            
    @handle_external_retryable_error
    def cancel_trigger_by_id(self, request:BrokerCancelTriggerRequest) ->BrokerActionResponse:
        """Cancel an existing trigger.
        """
        
        # 3️⃣ Call broker API
        response = self.fyers.cancel_gtt_order(data={"id":request.trigger_id})
        code=response.get("code",0)
        success= response.get("s", "error")

        if success=="ok":
            return BrokerActionResponse(id=str(response.get("id", "")))
        
        error_message = response.get("message", "Unknown error from broker API")
        map_status_to_error(status_code=code,base_message="Error in Cancelling Trigger",message=error_message)
          
