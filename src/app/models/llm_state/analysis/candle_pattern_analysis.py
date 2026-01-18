from pydantic import BaseModel
from typing import Literal,Optional
from constants.analysis import Trend,Bias


class CandleStickPatterAnalysisOutput(BaseModel):
    pattern_name:Optional[str]=None
    signal:Optional[str]=None
    reasoning:Optional[str]=None

__all__=["CandleStickPatterAnalysisOutput"]