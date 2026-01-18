from abc import ABC, abstractmethod
from typing import Any,List,Optional

from models.domain.orders import DiscretionaryOrderRequest
from dtos.persistence import UpdateDiscretionaryOrderRequestDTO


class DiscretionaryOrderRequestDBInterface(ABC):



    
    
    @abstractmethod
    def create(self,dr_request:DiscretionaryOrderRequest,uow:Any)->int:
        raise NotImplementedError
    

    @abstractmethod
    def get_by_id(self,id:int,uow:Any)->DiscretionaryOrderRequest:
        raise NotImplementedError


    @abstractmethod
    def get_by_id_for_update(self,id:int,uow:Any)->DiscretionaryOrderRequest:
        raise NotImplementedError


    @abstractmethod
    def update_by_id(self,id:int,data:UpdateDiscretionaryOrderRequestDTO,uow:Any)->None:
        raise NotImplementedError
    
    @abstractmethod
    def find_active_by_trade_position_id(self,trade_position_id:int,uow:Any)->Optional[DiscretionaryOrderRequest]:
        raise NotImplementedError
    
    @abstractmethod
    def find_by_trade_position_id(self,trade_position_id:int,uow:Any)->List[DiscretionaryOrderRequest]:
        raise NotImplementedError

    
    @abstractmethod
    def find_active_by_trade_position_id_for_update(self,trade_position_id:int,uow:Any)->List[DiscretionaryOrderRequest]:
        raise NotImplementedError
    
    @abstractmethod
    def find_all_completed_discretionary_requests_by_trade_position_and_session_id(self,trade_position_id:int,session_id:int,uow:Any)->List[DiscretionaryOrderRequest]:
        raise NotImplementedError




  
