
from abc import ABC, abstractmethod
from typing import Any,Optional,List

from models.domain import WatchItem
from dtos.persistence import UpdateWatchItemDTO


class WatchItemDBInterface(ABC):


    # @abstractmethod
    # def create_table(self, uow: Any) -> None:
    #     raise NotImplementedError
    

    @abstractmethod
    def create(self, watch_item: WatchItem, uow: Any) -> int:
        raise NotImplementedError
    

    @abstractmethod
    def get_by_id(self,id:int,uow:Any)->WatchItem:
        pass


    @abstractmethod
    def get_by_id_for_update(self,id:int,uow:Any)->WatchItem:
        pass


    @abstractmethod
    def get_by_symbol(self,symbol:str,uow:Any)->Optional[WatchItem]:
        pass


    @abstractmethod
    def update_by_id(self,id:int,data:UpdateWatchItemDTO,uow:Any)->WatchItem:
        pass

    
    @abstractmethod
    def delete_by_id(self,id:int,uow:Any)->WatchItem:
        pass


    @abstractmethod
    def find_by_watch_list_id(self,id:int,uow:Any)->List[WatchItem]:
        pass

    
    @abstractmethod
    def find_all_non_active_by_watch_list_id(self,watch_list_id:int,uow:Any)->List[WatchItem]:
        pass




    @abstractmethod
    def lock_watch_item_by_id(self,id:int,uow:Any)->bool:
        pass





