from dataclasses import dataclass,Field
from typing import Optional,List
from datetime import datetime
from constants.order import OrderStatus,OrderType
from core.time import Clock
from constants.agent import TradePositionState,TradePositionStatus



@dataclass
class UpdateTradePositionDTO:

    session_id: Optional[int]=None
    state:Optional[TradePositionState]=None
    status:Optional[TradePositionStatus]=None
    
    avg_entry_price:Optional[int]=None
    avg_exit_price:Optional[int]=None
    totay_qty_in:Optional[int]=None
    total_qty_out:Optional[int]=None

    realized_pct: Optional[float]=None
    realized_pnl: Optional[int]=None

    add_on_count: Optional[float]=None
    add_on_total_quantity: Optional[int]=None


__all__=["UpdateTradePositionDTO"]