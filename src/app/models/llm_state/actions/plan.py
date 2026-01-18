from constants.order import Side
from models.llm_state.base import WithReasoning
from models.llm_state.actions.params import OrderParams,DiscretionaryOrderRequestParams
from typing import  Literal,Union


class OrderPlan(WithReasoning):
    """Defines the complete plan for a single trade entry."""

    order_details: Union[OrderParams, DiscretionaryOrderRequestParams]


# Using your preferred name: ExitTriggerSetup
class ExitTriggerPlan(WithReasoning):
    """Bundles the initial stop-loss and take-profit parameters for a trade."""
    stop_loss: float
    take_profit: float

class FixedPriceOrderPlan(WithReasoning):
    order_details: OrderParams  # ✅ GUARANTEES price exists


__all__=["OrderPlan","ExitTriggerPlan","FixedPriceOrderPlan"]

    # side: Literal[Side.BUY, Side.SELL]
    # side: Literal[Side.BUY, Side.SELL]