
from typing import Optional
from datetime import datetime
from pydantic import BaseModel, StrictInt
from constants.order import Side,OrderStatus,OrderValidity,OrderType
from constants.market import Segment,Exchange

class BrokerOrderInfo(BaseModel):
    order_id:str
    client_order_id:str

    symbol:str
    segment:Segment
    exchange:Exchange
    order_type:OrderType
    side:Side
    quantity:StrictInt
    remaining_quantity:StrictInt
    status:OrderStatus
    created_at:datetime
    validity:OrderValidity


    limit_price:Optional[StrictInt]=None
    stop_price:Optional[StrictInt]=None
    avg_traded_price:Optional[StrictInt]=None

    execution_price:Optional[StrictInt]=None


__all__=["BrokerOrderInfo"]