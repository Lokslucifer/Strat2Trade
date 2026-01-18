
from typing import Optional
from models.llm_state.base import WithReasoning
from pydantic import Field

# class StrategyStatusAnalysisOutput(WithReasoning):
#     is_intact: bool

class StrategyIntegrityStatus(WithReasoning):
    is_intact: bool

class StrategyIdentification(WithReasoning):
    strategy_id: Optional[int] = None
    confidence_score: float=Field(..., ge=0, le=1)

# class StrategyIdentificationAnalysisOutput(WithReasoning):
#     strategy_id: Optional[int] = None
#     confidence_score: float=Field(..., ge=0, le=1)


# __all__=["StrategyStatusAnalysisOutput","StrategyIdentificationAnalysisOutput"]
__all__=["StrategyIntegrityStatus","StrategyIdentification"]