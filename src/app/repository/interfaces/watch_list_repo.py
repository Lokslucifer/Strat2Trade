
from abc import ABC, abstractmethod
from typing import Any,List
from models.domain import WatchList
from dtos.persistence import UpdateWatchListDTO


class WatchListDBInterface(ABC):


    # @abstractmethod
    # def create_table(self,uow:Any):
    #     raise NotImplementedError


    @abstractmethod
    def create(self, watch_list: WatchList, uow: Any) -> int:
        raise NotImplementedError
    

    @abstractmethod
    def get_by_id(self,id:int,uow:Any)->WatchList:
        raise NotImplementedError


    @abstractmethod
    def get_by_id_for_update(self,id:int,uow:Any)->WatchList:
        raise NotImplementedError

    @abstractmethod
    def update_by_id_for_update(self,id:int,data:UpdateWatchListDTO,uow:Any):
        raise NotImplementedError


    @abstractmethod
    def find_all_for_update(self,uow:Any)->List[WatchList]:
        raise NotImplementedError





    




