from dataclasses import dataclass
from typing import Optional
from constants.market import Exchange,Segment


# ---------------- Watchlist ----------------
@dataclass
class WatchItem:
    id: Optional[int]
    watch_list_id: int        # Name of the fund or portfolio group
    name:str
    symbol: str     # Stock ticker symbol
    exchange: Exchange    # Name of the exchange (e.g., NSE, NASDAQ)
    segment: Segment   # Segment: equity, futures, options, etc.
    info:str
    is_active: bool = False

__all__=["WatchItem"]