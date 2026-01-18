
from dataclasses import dataclass
from typing import Optional,Dict
from constants.market import TimeInterval
from constants.agent import TimeFrameLevel
@dataclass
class UpdateWatchListDTO:

    # e.g., "large_cap", "mid_cap", "small_cap","electric","nifty"
    name: Optional[str]=None  

    time_frames:Optional[Dict[TimeFrameLevel,TimeInterval]]=None

    # Allocation
    allocation_ratio: Optional[float]=None        # % of total capital allocated

    # Risk & Trades
    risk_per_trade: Optional[float]=None          # % of allocated capital risked per trade
    total_risk_exposure: Optional[float]=None           # current total risk exposure in this category

    max_trade_positions_limit: Optional[int]=None
    trade_positions_open: Optional[int]=None
    trade_positions_filled: Optional[int]=None

    max_addon_positions_limit:Optional[int]=None
    addon_positions_open:Optional[int]=None #i will buy(still planning and i need reservation)
    addon_positions_filled: Optional[int]=None #(I placed real order)

    # Performance
    realized_pnl:Optional[float]=None
    realized_pct:Optional[float]=None
    unrealized_pnl:Optional[float]=None

__all__=["UpdateWatchListDTO"]