from typing import Optional
from models.domain import Strategy
from pydantic import BaseModel


class SetupSignal(BaseModel):
    strategy:Optional[Strategy]
    reasoning:str
    confidence:float=0
    rr_ratio:float=0
    risk:float=0
    reward:float=0