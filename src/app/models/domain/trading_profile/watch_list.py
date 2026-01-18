from dataclasses import dataclass, field
from typing import Optional, Dict,TypedDict
from constants.agent import TimeFrameLevel
from constants.market import TimeInterval



@dataclass
class WatchList:
    # --- Required fields ---
    name: str  # e.g., "large_cap", "mid_cap", "small_cap", "electric", "nifty"

    # --- Default fields ---
    time_frame_mapping: Dict[TimeFrameLevel, TimeInterval] = field(default_factory=dict)

    id: Optional[int] = None

    # Allocation
    allocation_weight: float = 0.0

    # Risk & Trades
    risk_per_trade: float = 0.0
    total_risk_exposure: float = 0.0

    max_trade_positions_limit: int = 0
    trade_positions_active: int = 0


    max_addon_positions_limit: int = 0
    addon_positions_active: int = 0      # planning/reservation

    addon_positions_filled: int = 0    # actual placed order

    trade_positions_filled: int = 0

    # Performance
    realized_pnl: float = 0.0
    realized_pct: float = 0.0
    unrealized_pnl: float = 0.0


__all__=["WatchList"]