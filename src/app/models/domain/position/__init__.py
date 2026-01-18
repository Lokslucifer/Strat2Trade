from dataclasses import dataclass, field
from typing import Optional, Literal
from datetime import datetime
from constants.agent import TradePositionState,TradePositionStatus
from constants.market import ExposureSide
from core.time import Clock


@dataclass
class TradePosition:
    # ----- Non-default fields -----

    risk_reward_ratio: float
    confidence_score: float
    reasoning: str

    watch_item_id: int
    watch_list_id: int
    strategy_id: int
    strategy_version_id:int

    exposure_side:ExposureSide
  

    # ----- Default fields -----
    id: Optional[int]=None
    session_id: int=0 
    state:TradePositionState=TradePositionState.START
    status:TradePositionStatus=TradePositionStatus.OPEN
    
    avg_entry_price:int =0
    avg_exit_price:int=0
    totay_qty_in:int=0
    total_qty_out:int=0

    realized_pct: float = 0
    realized_pnl: int = 0

    add_on_count: float = 0.0
    add_on_total_quantity: int = 0


    created_at: datetime = field(default_factory=Clock.now)
    completed_at:Optional[datetime]=None

    # unrealized_pnl: int = 0
    # is_managing:bool
    # last_managed_at:Optional[datetime]=None
    # last_synchronised_at:Optional[datetime]=None
    # last_dr_requests_handled_at:Optional[datetime]=None
    

