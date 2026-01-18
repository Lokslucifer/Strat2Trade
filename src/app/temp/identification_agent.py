class WithReasoning(BaseModel):
    """Base class for any model that requires a 'reasoning' justification."""
    reasoning: str

# Using your preferred name: ExitTriggerSetup
class ExitTriggerPlan(WithReasoning):
    """Bundles the initial stop-loss and take-profit parameters for a trade."""
    stop_loss: float
    take_profit: float

class FixedPriceOrderPlan(WithReasoning):
    side: Literal[Side.BUY, Side.SELL]
    order_details: OrderParams  # ✅ GUARANTEES price exists


class EstimatedEntryExit:
    entry:FixedPriceOrderPlan
    risk:ExitTriggerPlan

class RiskRewardProfile(BaseModel):
    rr_ratio:float
    risk:float
    reward:float

class StrategyIdentificationAnalysisOutput(WithReasoning):
    strategy_id: Optional[int] = None
    confidence_score: float= Field(..., ge=0, le=1)

class IdentificationAgentOutput(BaseModel):
    identifier:StrategyIdentificationAnalysisOutput
    estimated:Optional[EstimatedEntryExit]=None
    rr_profile:Optional[RiskRewardProfile]=None
