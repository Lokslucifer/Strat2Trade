

from pydantic import BaseModel, StrictInt
from typing import Optional
from datetime import datetime

from constants.order import Side,OrderStatus,OrderValidity
from constants.market import Segment,Exchange


class BrokerOCOTriggerInfo(BaseModel):
    trigger_id:str
    symbol:str
    side:Side
    segment:Segment
    exchange:Exchange

    #For OCO trigger
    stop_loss:StrictInt
    take_profit:StrictInt

    #For Single Gtt trigger
    # trigger_price:Optional[StrictInt]

    side:Side
    quantity:StrictInt
    # remaining_quantity:StrictInt
    status:OrderStatus
    created_at:datetime
    validity:OrderValidity
    order_id:Optional[str]=None



__all__=["BrokerOCOTriggerInfo"]