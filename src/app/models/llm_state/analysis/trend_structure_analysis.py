from pydantic import BaseModel
from typing import Literal,Optional
from constants.analysis import Trend,Bias


class TrendStructureAnalysisOutput(BaseModel):
    trend: Literal[Trend.UPTREND,Trend.DOWNTREND,Trend.RANGE_BOUND,Trend.CONSOLIDATED]
    bias:Literal[Bias.UPWARD,Bias.DOWNWARD,Bias.SIDEWAYS]
    support:float
    resistance:float
    reasoning: str


__all__=["TrendStructureAnalysisOutput"]