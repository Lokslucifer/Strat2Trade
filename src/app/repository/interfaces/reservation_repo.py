from abc import ABC, abstractmethod
from typing import Any,List,Optional
from models.domain import Reservation,ReservationLedger
from dtos.persistence import UpdateReservationDTO,UpdateReservationLedgerDTO



class ReservationDBInterface(ABC):

    @abstractmethod
    def create_table(self,uow:Any):
        raise NotImplementedError
    

    
    
    @abstractmethod
    def create(self,reservation:Reservation,uow:Any)->int:
        raise NotImplementedError
    
    @abstractmethod
    def find_active_by_trade_position_id(self,trade_position_id:int,uow:Any)->Optional[Reservation]:
        raise NotImplementedError
    
    @abstractmethod
    def find_active_by_trade_position_id_for_update(self,trade_position_id:int,uow:Any)->Optional[Reservation]:
        raise NotImplementedError
    


    

    



    @abstractmethod
    def update_reservation_by_id(self,id:int,data:UpdateReservationDTO,uow:Any):
        raise NotImplementedError
    
        
    # @abstractmethod
    # def get_reservation_by_trade_position_id(self,trade_position_id:int,uow:Any)->Reservation:
    #     raise NotImplementedError
    
    # @abstractmethod
    # def get_reservation_by_trade_position_id_for_update(self,trade_position_id:int,uow:Any)->Reservation:
    #     raise NotImplementedError

