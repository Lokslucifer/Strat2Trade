from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime

from constants.order import OrderType,Side,OrderStatus,OrderValidity
from constants.agent import Intent
from constants.market import ExposureSide

from core.time import Clock

# ---------------------------------------
# NormalOrder
# ---------------------------------------
@dataclass
class NormalOrder:
    trade_position_id: int
    client_order_id:str


    side: Side
    requested_qty:int
    quantity: int
    order_type: OrderType
    intent: Intent
    exposure_side:ExposureSide
    validity:OrderValidity

    status: OrderStatus
    created_session_id:int

    last_action_id:int

    id: Optional[int] = None
    broker_transaction_id: Optional[str]=None
    limit_price: Optional[int] = None
    stop_price: Optional[int] = None
    allocated_capital: Optional[int] = None

    created_at: datetime = field(default_factory=Clock.now)
   

    avg_traded_price: int=0
    filled_qty:int=0



    completed_session_id:Optional[int]=None
    completed_at:Optional[datetime]=None

    error_msg:Optional[str]=None


    broker_completion_report:Optional[dict]=None




__all__=["NormalOrder"]