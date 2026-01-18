from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime

from constants.order import OrderValidity
from constants.agent import DiscretionaryRequestStatus
from constants.agent import Intent

from core.time import Clock




# ---------------------------------------
# DiscretionaryOrderRequest
# ---------------------------------------
@dataclass
class DiscretionaryOrderRequest:
 
    intent: Intent
    instruction: str
    status: DiscretionaryRequestStatus
    validity: OrderValidity
    
    created_session_id:int
    trade_position_id: int
    last_action_id:int

    id: Optional[int] = None

    created_at: datetime = field(default_factory=Clock.now)
    order_id: Optional[int] = None

    completed_session_id:Optional[int]=None
    completed_at:Optional[datetime]=None




__all__=["DiscretionaryOrderRequest"]