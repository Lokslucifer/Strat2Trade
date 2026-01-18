from abc import ABC, abstractmethod
from typing import Any,List
from models.memory import DecisionRecord
from dtos.persistence import UpdateDecisionRecordDTO



class DecisionRecordDBInterface(ABC):

    
    @abstractmethod
    def create(self,decision_record:DecisionRecord,uow:Any)->int:
        raise NotImplementedError

    @abstractmethod
    def get_by_id(self,id:int,uow:Any)->DecisionRecord:
        raise NotImplementedError
    
    @abstractmethod
    def get_by_id_for_update(self,id:int,uow:Any)->DecisionRecord:
        raise NotImplementedError
    
    @abstractmethod
    def update_by_id(self,id:int,data:UpdateDecisionRecordDTO,uow:Any):
        raise NotImplementedError
    
    @abstractmethod
    def find_all_active_by_trade_position_id(self,trade_position_id:int,uow:Any)->List[DecisionRecord]:
        raise NotImplementedError
    


