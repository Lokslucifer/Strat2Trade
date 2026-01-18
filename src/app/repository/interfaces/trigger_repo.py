from abc import ABC, abstractmethod
from typing import Any,Optional,List

from models.domain import OCOTrigger
from dtos.persistence import UpdateOCOTriggerDTO


class OCOTriggerDBInterface(ABC):


    # @abstractmethod
    # def create_table(self,uow:Any):
    #     pass


    @abstractmethod
    def create(self,oco_trigger:OCOTrigger,uow:Any)->int:
        pass


    @abstractmethod
    def get_by_id(self,id:int,uow:Any)->OCOTrigger:
        pass


    @abstractmethod
    def get_by_id_for_update(self,id:int,uow:Any)->OCOTrigger:
        pass




    @abstractmethod
    def update_by_id(self,id:int,data:UpdateOCOTriggerDTO,uow:Any)->None:
        pass

    @abstractmethod
    def find_active_by_trade_position_id(self,trade_position_id:int,uow:Any)->Optional[OCOTrigger]:
        pass

    @abstractmethod
    def find_all_active_by_trade_position_id(self,trade_position_id:int,uow:Any)->List[OCOTrigger]:
        pass

    # @abstractmethod
    # def find_all_active_oco_triggers_by_trade_position_id_for_update(self,trade_position_id:int,uow:Any)->List[OCOTrigger]:
    #     pass


    # @abstractmethod
    # def find_all_completed_oco_triggers_by_trade_position_and_session_id(self,trade_position_id:int,session_id:int,uow:Any)->List[OCOTrigger]:
    #     raise NotImplementedError



    # @abstractmethod
    # def find_pending_OCOTrigger_by_trade_position_id(self,trade_position_id:int,uow:Any)->Optional[OCOTrigger]:
    #     pass


    # @abstractmethod
    # def find_pending_OCOTrigger_by_trade_position_id_for_update(self,trade_position_id:int,uow:Any)->Optional[OCOTrigger]:
    #     pass

  


