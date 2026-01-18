from pydantic import BaseModel
from typing import Literal,Optional
from constants.analysis import Trend,Bias


class IndicatorAnalysisOutput(BaseModel):
    reasoning: str
    overview:str

__all__=["IndicatorAnalysisOutput"]