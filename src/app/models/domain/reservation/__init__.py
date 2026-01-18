from dataclasses import dataclass
from typing import Optional, Literal
from constants.agent import Intent



@dataclass
class ReservationLedger:

    total_reserved_capital:int=0
    id: Optional[int] = None



@dataclass
class Reservation:
    trade_position_id: int

    #Store in lowest quantity (For indian rupees,stored as paisas)

    max_capital: int          # ORIGINAL cap for this trade/addon
    available_capital: int         # planned (not yet ordered)
    locked_capital:int = 0
    committed_capital: int = 0   # in active orders
    active_capital: int = 0   # live position exposure

    is_active:bool=True

    # intent: Literal[Intent.ENTER, Intent.MANAGE] = Intent.ENTER
    id: Optional[int] = None

    def assert_integrity(self):
        assert self.available_capital+self.locked_capital + self.committed_capital + self.active_capital == self.max_capital,  \
            f"Cap desync on trade {self.trade_position_id}"
