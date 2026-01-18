from abc import ABC, abstractmethod
from typing import Any,List

from models.domain import TradePosition
from dtos.persistence import UpdateTradePositionDTO



class TradePositionDBInterface(ABC):


    # @abstractmethod
    # def create_table(self,uow:Any):
    #     pass


    @abstractmethod
    def create(self,trade_position:TradePosition,uow:Any)->int:
        pass


    @abstractmethod
    def get_by_id(self,id:int,uow:Any)->TradePosition:
        pass


    @abstractmethod
    def get_by_id_for_update(self,id:int,uow:Any)->TradePosition:
        pass


    @abstractmethod
    def update_by_id(self,id:int,data:UpdateTradePositionDTO,uow:Any)->None:
        pass

    @abstractmethod
    def find_all_active(self,uow:Any)->List[TradePosition]:
        pass

    

