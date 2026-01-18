from dataclasses import dataclass
from typing import Optional
from constants.market import Exchange



@dataclass
class UpdateWatchItemDTO:
    watch_list_id: Optional[int]=None        # Name of the fund or portfolio group
    exchange: Optional[Exchange]=None    # Name of the exchange (e.g., NSE, NASDAQ)
    info:Optional[str]=None
    active:Optional[bool]=None

__all__=["UpdateWatchItemDTO"]