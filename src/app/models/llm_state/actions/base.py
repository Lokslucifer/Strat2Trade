from typing import Optional, Union
from pydantic import BaseModel
from typing_extensions import Literal

from models.llm_state.base import WithReasoning
from models.llm_state.actions.plan import  OrderPlan,ExitTriggerPlan
from constants.agent import Intent
from enum  import Enum


# ============================
#  ACTION BASE (BEST PATTERN)
# ============================

class ActionBase(WithReasoning):
    """Base class for all actions. Every action must have reasoning."""
 
class DoNothingAction(ActionBase):
    pass

class EntryAction(ActionBase):
    order_plan: OrderPlan


class RiskAction(ActionBase):
    risk_plan: ExitTriggerPlan


class ExitAction(ActionBase):
    order_plan:OrderPlan


class PositionAction(ActionBase):
    intent:Literal[Intent.SCALE_IN,Intent.SCALE_OUT]
    order_plan: OrderPlan

    # intent:Intent=Intent.EXIT
    # intent:Intent=Intent.ENTER
    # intent:Intent=Intent.EXIT
   # intent:Intent
    # intent:Intent=Literal[Inte]
# decision: Literal["Goal Reached","SetUp Failed"]

__all__=["DoNothingAction","EntryAction","ExitAction","RiskAction"]