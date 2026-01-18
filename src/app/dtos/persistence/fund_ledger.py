from dataclasses import dataclass
from typing import Optional



@dataclass
class UpdateReservationLedgerDTO:
    total_reserved_capital: Optional[int] = None   # planned, not yet decided
    # total_locked_capital: Optional[int] = None     # decided, not yet sent

