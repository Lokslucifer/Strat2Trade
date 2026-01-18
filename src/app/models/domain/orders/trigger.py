from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime

from constants.order import Side,OrderStatus,OrderValidity
from constants.market import ExposureSide


from core.time import Clock



# ---------------------------------------
# OCOTrigger
# ---------------------------------------
@dataclass
class OCOTrigger:

    side: Side
    status: OrderStatus
    exposure_side:ExposureSide
    validity:OrderValidity


    trade_position_id: int
    created_session_id:int
    last_action_id:int

    stop_loss: int
    take_profit:int

    id: Optional[int] = None
    broker_transaction_id: Optional[str] = None

    created_at: datetime = field(default_factory=Clock.now)

    completed_session_id:Optional[int]=None
    completed_at:Optional[datetime]=None

    error_msg:Optional[str]=None
    
    # broker_completion_report:Optional[dict]=None

__all__=["OCOTrigger"]