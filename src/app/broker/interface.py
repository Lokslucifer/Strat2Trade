from abc import ABC, abstractmethod
from typing import Dict, Optional, Literal, Any
from constants.market import Segment,Exchange
from constants.order import Side,OrderType
from dtos.broker.response import BrokerFundInfo,BrokerActionResponse,BrokerHoldingInfo,BrokerOrderInfo,BrokerOCOTriggerInfo
from dtos.broker.request import BrokerPlaceOrderRequest,BrokerModifyOrderRequest,BrokerCancelOrderRequest,BrokerPlaceOCOTriggerRequest,BrokerModifyOCOTriggerRequest,BrokerCancelTriggerRequest

class BrokerInterface(ABC):

    """
    Abstract base class defining the interface for a trading broker, optimized for trading system.
    This interface provides methods to interact with a trading platform, such as retrieving account
    information, placing orders, and managing existing orders. 
    """
    
    @abstractmethod
    def authenticate(self):
        raise NotImplementedError

    @abstractmethod
    def get_funds(self) -> BrokerFundInfo:
        raise NotImplementedError

    @abstractmethod
    def get_holdings_info_by_symbol_segment_exchange(self,symbol:str,segment:str,exchange:str) -> Optional[BrokerHoldingInfo]:
        raise NotImplementedError

    @abstractmethod
    def get_order_info_by_id(self,order_id:str) ->BrokerOrderInfo:
        raise NotImplementedError
    
    @abstractmethod
    def get_order_info_by_client_order_id(self,client_order_id:str) ->BrokerOrderInfo:
        raise NotImplementedError

    @abstractmethod
    def get_trigger_info_by_id(self,trigger_id:str)->BrokerOCOTriggerInfo:
        raise NotImplementedError


    @abstractmethod
    def place_order(
        self,
        request:BrokerPlaceOrderRequest
    ) -> BrokerActionResponse:
        raise NotImplementedError

    @abstractmethod
    def place_trigger(
        self,
        request:BrokerPlaceOCOTriggerRequest
    ) -> BrokerActionResponse:
        raise NotImplementedError

    @abstractmethod
    def modify_order_by_id(
        self,
        request:BrokerModifyOrderRequest
    ) -> BrokerActionResponse:
        raise NotImplementedError

    @abstractmethod
    def modify_trigger_by_id(
        self,
        request:BrokerModifyOCOTriggerRequest
    ) ->BrokerActionResponse:
        raise NotImplementedError

    @abstractmethod
    def cancel_order_by_id(self, request:BrokerCancelOrderRequest) -> BrokerActionResponse:
        raise NotImplementedError

    @abstractmethod
    def cancel_trigger_by_id(self,request:BrokerCancelTriggerRequest) -> BrokerActionResponse:
        raise NotImplementedError

