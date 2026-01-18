from pydantic import BaseModel
from typing import Literal, Optional,Union
from constants.order import OrderType,Side



# --- 1. Core Data Structures & Parameters ---

class OrderParams(BaseModel):
    """Defines the parameters for a standard order."""
    order_type: Literal[OrderType.MARKET, OrderType.LIMIT, OrderType.STOP, OrderType.STOP_LIMIT]
    limit_price: Optional[float] = None
    stop_price: Optional[float] = None

class DiscretionaryOrderRequestParams(BaseModel):
    """Defines an instruction for a non-standard, specialist order."""
    instruction: str


__all__=["OrderParams","DiscretionaryOrderRequestParams"]