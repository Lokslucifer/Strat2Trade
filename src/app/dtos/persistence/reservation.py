from dataclasses import dataclass
from typing import Optional, Literal
from constants.agent import Intent


@dataclass
class UpdateReservationDTO:


    available_capital: Optional[int]=None         # planned (not yet ordered)
    locked_capital:Optional[int]=None
    committed_capital: Optional[int]=None   # in active orders
    active_capital: Optional[int]=None
    is_active:Optional[bool]=None




__all__=["UpdateReservationDTO"]