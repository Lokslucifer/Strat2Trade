
from typing import Optional
from models.domain import Strategy

class StrategyIdentificationAgent:
    strategy:Optional[Strategy]
    estimated_entry_price:float
    confidence:float
    reasoning:str
    rr_ratio:float
    risk:float
    reward:float




