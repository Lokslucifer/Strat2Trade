from dataclasses import dataclass
from typing import Optional
from constants.order import OrderStatus
from datetime import datetime


@dataclass
class UpdateDiscretionaryOrderRequestDTO:
    instruction:Optional[str]=None
    status:Optional[OrderStatus]=None
    completed_session_id:Optional[int]=None
    completed_at:Optional[datetime]=None


__all__=["UpdateDiscretionaryOrderRequestDTO"]