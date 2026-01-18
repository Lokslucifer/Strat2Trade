from __future__ import annotations

from typing import Optional, Union

# --- External imports (as per your existing system) ---
from constants.order import Side, OrderType, OrderValidity
from constants.agent import Intent,TradePositionState
from dataclasses import dataclass



@dataclass
class PlaceNormalOrder:
    """Represents a trade order placed by the agent."""

    side: Side
    order_type: OrderType
    intent: Intent
    limit_price: Optional[int]=None
    stop_price: Optional[int] = None
    validity: OrderValidity = OrderValidity.DAY


#It  create request for specialist to find a entry point to enter the trade
@dataclass
class PlaceDiscretionaryOrderRequest:

    side:Side
    intent:Intent
    instruction:str
    validity:OrderValidity=OrderValidity.DAY
    #Discretionary order request->discretionary agent fetches the requests and 
    #Check for suitable conditions and generate a new action record for
    #placement.

@dataclass
class PlaceOCOTrigger:

    stop_loss: int
    take_profit: int
    validity:OrderValidity=OrderValidity.GTT


@dataclass
class CancelNormalOrder:
    id:int

@dataclass
class CancelDiscretionaryOrderRequest:
    id:int


@dataclass
class CancelOCOTrigger:
    id:int


@dataclass
class DoNothingRequest:
    target:str

@dataclass
class TransitionStateRequest:
    state:TradePositionState
    

@dataclass
class UpdateNormalOrder:
    id:int
    order_type: OrderType
    limit_price: Optional[int]=None
    stop_price: Optional[int] = None


#After the specialist  found the entry point, it places this order

@dataclass
class UpdateTrigger:
    id:int
    stop_loss: int
    take_profit: int



# Define the type alias first
ActionRequest = Union[

    PlaceNormalOrder,
    PlaceDiscretionaryOrderRequest,
    PlaceOCOTrigger,
    
    UpdateNormalOrder,
    UpdateTrigger,

    CancelNormalOrder,
    CancelDiscretionaryOrderRequest,
    CancelOCOTrigger,
    
    DoNothingRequest,
    TransitionStateRequest
]
