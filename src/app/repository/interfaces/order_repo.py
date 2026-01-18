from abc import ABC, abstractmethod
from typing import Any,List,Optional

from models.domain import NormalOrder
from dtos.persistence import UpdateNormalOrderDTO


class NormalOrderDBInterface(ABC):


    # @abstractmethod
    # def create_table(self,uow:Any):
    #     pass
    #Find is used for record with 1-1 link and may or may not exist
    #if multiple exists, error is throwed
    #Find one/all is used to filter by a condition and fetch it
    #one->fetch first one available, all->fetch all


    @abstractmethod
    def create(self,order:NormalOrder,uow:Any)->int:
        pass


    @abstractmethod
    def get_by_id(self,id:int,uow:Any)->NormalOrder:
        pass

    @abstractmethod
    def find_active_by_last_action_id(self,last_action_id:int,uow:Any)->Optional[NormalOrder]:
        pass



    @abstractmethod
    def get_by_id_for_update(self,id:int,uow:Any)->NormalOrder:
        pass


    @abstractmethod
    def update_by_id(self,id:int,data:UpdateNormalOrderDTO,uow:Any)->None:
        pass

    @abstractmethod
    def find_active_by_trade_position_id(self,trade_position_id:int,uow:Any)->Optional[NormalOrder]:
        pass

    @abstractmethod
    def find_all_active_by_trade_position_id(self,trade_position_id:int,uow:Any)->List[NormalOrder]:
        pass

    
    # @abstractmethod
    # def find_all_active_orders_by_trade_position_id(self,trade_position_id:int,uow:Any)->List[NormalOrder]:
    #     pass


    

    @abstractmethod
    def find_all_completed_orders_by_trade_position_and_session_id(self,trade_position_id:int,session_id:int,uow:Any)->List[NormalOrder]:
        raise NotImplementedError







  
