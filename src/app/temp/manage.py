

class WithReasoning(BaseModel):
    """Base class for any model that requires a 'reasoning' justification."""
    reasoning: str


class OrderParams(BaseModel):
    """Defines the parameters for a standard order."""
    order_type: Literal[OrderType.MARKET, OrderType.LIMIT, OrderType.STOP, OrderType.STOP_LIMIT]
    limit_price: Optional[float] = None
    stop_price: Optional[float] = None

class DiscretionaryOrderRequestParams(BaseModel):
    """Defines an instruction for a non-standard, specialist order."""
    instruction: str


class OrderPlan(WithReasoning):
    """Defines the complete plan for a single trade entry."""
    side: Literal[Side.BUY, Side.SELL]
    order_details: Union[OrderParams, DiscretionaryOrderRequestParams]


# Using your preferred name: ExitTriggerSetup
class ExitTriggerPlan(WithReasoning):
    """Bundles the initial stop-loss and take-profit parameters for a trade."""
    stop_loss: float
    take_profit: float


class ActionBase(WithReasoning):
    pass

class DoNothingAction(ActionBase):
    pass

class EntryAction(ActionBase):
    order_plan: OrderPlan



class RiskAction(ActionBase):
    risk_plan: ExitTriggerPlan

class PositionAction(ActionBase):
    order_plan: OrderPlan



class ManagementActions(BaseModel):
    position: Union[DoNothingAction, PositionAction]
    risk: Union[DoNothingAction, RiskAction]


class StrategyStatusAnalysisOutput(WithReasoning):
    is_intact: bool


class ManagementPhaseOutput(BaseModel):
    strategy_status: StrategyStatusAnalysisOutput
    actions: ManagementActions