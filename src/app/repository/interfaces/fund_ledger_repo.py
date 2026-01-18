from abc import ABC, abstractmethod
from typing import Any, List, Optional

from models.domain import Reservation,ReservationLedger
from dtos.persistence import UpdateReservationDTO,UpdateReservationLedgerDTO


class ReservationLedgerDBInterface(ABC):
    """
    Repository interface for managing ActionRecord persistence.
    """

    # -----------------------------
    # Table / Schema Management
    # -----------------------------


    @abstractmethod
    def create_table(self, uow: Any) -> None:
        raise NotImplementedError
    
    @abstractmethod
    def get_for_update(self,uow:Any)->ReservationLedger:
        raise NotImplementedError
    
    @abstractmethod
    def update(self,data:UpdateReservationLedgerDTO,uow:Any):
        raise NotImplementedError
    
