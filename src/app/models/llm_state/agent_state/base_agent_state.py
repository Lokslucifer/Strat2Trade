from typing import List, Dict, Optional,Annotated,Any,Union
from pydantic import BaseModel, ConfigDict, Field
import pandas as pd

from langchain.schema import BaseMessage
from models.domain.orders import NormalOrder,Trigger,DiscretionaryOrderRequest
from models.domain.trading_profile import Strategy
from constants.agent import TimeFrameLevel
from constants.market import TimeInterval
from models.llm_state.agent_output import *
from models.llm_state.base import ToolCall
from models.llm_state.agent_output import AgentOutput
from models.llm_state.context import TradeManagementDecisionContext,StrategyIdentificationDecisionContext


def merge_dicts(d1: dict, d2: dict) -> dict:
    return {**d1, **d2}

class BaseAgentState(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    context:Union[TradeManagementDecisionContext,StrategyIdentificationDecisionContext]

    tool_cache: Dict[str, Any] =Field(default_factory=dict)

    messages: List[BaseMessage] = Field(default_factory=list)

    tool_used:Dict[str,bool]=Field(default_factory=dict)

    intermediate_output:Optional[Union[List[ToolCall],AgentOutput]]

    # intermediate_output:Union[List[Tool,]]


    

__all__=["BaseAgentState"]