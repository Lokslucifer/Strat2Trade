from abc import ABC, abstractmethod
from typing import Any,List

from models.domain import Strategy
from dtos.persistence import UpdateStrategyDTO


class StrategyDBInterface(ABC):


    @abstractmethod
    def create_table(self,uow:Any):
        raise NotImplementedError


    @abstractmethod
    def create_strategy(self,strategy:Strategy,uow:Any)->int:
        raise NotImplementedError


    @abstractmethod
    def get_strategy_by_id(self,id:int,uow:Any)->Strategy:
        raise NotImplementedError


    @abstractmethod
    def get_strategy_by_id_for_update(self,id:int,uow:Any)->Strategy:
        raise NotImplementedError


    @abstractmethod
    def update_strategy_by_id(self,id:int,data:UpdateStrategyDTO,uow:Any)->None:
        raise NotImplementedError


    @abstractmethod
    def delete_strategy_by_id(self,id:int,uow:Any)->None:
        raise NotImplementedError
    

    @abstractmethod
    def find_all_by_watch_list_id(self,uow:Any)->List[Strategy]:
        raise NotImplementedError
    

    @abstractmethod
    def attach_watch_list(self,strategy_id:int,watch_list_id:int,uow:Any):
        raise NotImplementedError
    

    @abstractmethod
    def detach_watch_list(self,strategy_id:int,watch_list_id:int,uow:Any):
        raise NotImplementedError
    

    

    
    


