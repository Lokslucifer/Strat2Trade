from pydantic import BaseModel, StrictInt

from typing import Optional
import datetime

from constants.market import Segment,Exchange

class BrokerHoldingInfo(BaseModel):
    symbol:str
    segment:Segment
    exchange:Exchange
    quantity:StrictInt
    
    avg_entry_price:StrictInt
    market_price:StrictInt
    pnl:float
    remaining_quantity:Optional[StrictInt]=None

__all__=["BrokerHoldingInfo"]