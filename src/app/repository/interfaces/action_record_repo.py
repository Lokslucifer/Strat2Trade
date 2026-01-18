from abc import ABC, abstractmethod
from typing import Any, List, Optional

from models.memory import ActionRecord
from dtos.persistence import UpdateActionRecordDTO



class ActionRecordDBInterface(ABC):
    """
    Repository interface for managing ActionRecord persistence.
    """

    # -----------------------------
    # CRUD
    # -----------------------------
    @abstractmethod
    def create(self, action_record: ActionRecord, uow: Any) -> int:
        pass

    @abstractmethod
    def get_by_id(self, id: int, uow: Any) -> Optional[ActionRecord]:
        pass

    @abstractmethod
    def get_by_id_for_update(self, id: int, uow: Any) -> Optional[ActionRecord]:
        pass

    @abstractmethod
    def update_by_id(
        self,
        id: int,
        data: UpdateActionRecordDTO,
        uow: Any
    ) -> None:
        pass

    # -----------------------------
    # Queries
    # -----------------------------
    @abstractmethod
    def find_by_trade_position_and_session_id(
        self,
        trade_position_id: int,
        session_id: int,
        uow: Any
    ) -> List[ActionRecord]:
        pass

    @abstractmethod
    def find_completed_by_trade_position_and_session_id(
        self,
        trade_position_id: int,
        session_id: int,
        uow: Any
    ) -> List[ActionRecord]:
        pass

    @abstractmethod
    def find_all_by_decision_id_for_update(
        self,
        decision_id: int,
        order_by:str,
        uow: Any
    ) -> List[ActionRecord]:
        pass

    
    @abstractmethod
    def find_all_by_decision_id(
        self,
        decision_id: int,
        order_by:str,
        uow: Any
    ) -> List[ActionRecord]:
        pass

    

