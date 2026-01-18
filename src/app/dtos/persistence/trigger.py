
from dataclasses import dataclass,field
from typing import Optional,List
from datetime import datetime
from constants.order import OrderStatus,OrderType
from core.time import Clock


@dataclass
class UpdateOCOTriggerDTO:
    broker_transaction_id:Optional[str]=None
    take_profit:Optional[int]=None
    stop_loss:Optional[int]=None
    status:Optional[OrderStatus]=None

    completed_session_id:Optional[int]=None
    completed_at:Optional[datetime]=None

    error_msg:Optional[str]=None
    
__all__=["UpdateOCOTriggerDTO"]