
from models.llm_state.analysis import StrategyIntegrityStatus,StrategyIdentification
from models.llm_state.actions import EntryActions,ManagementActions,ExitAction
from  typing import Union

from typing import Optional
from pydantic import BaseModel,Field

from constants.order import Side
from models.llm_state.actions import *


from models.llm_state.base import WithReasoning

class EstimatedEntryExit(WithReasoning):

    entry_price: float = Field(..., description="Price at which the position should be opened")

    take_profit: float = Field(
        ...,
        description="Price where profit should be booked when the strategy works as expected"
    )

    stop_loss: float = Field(
        ...,
        description="Price where the position must be closed because the strategy is invalid"
    )



class RiskRewardProfile(BaseModel):
    rr_ratio:float
    risk:float
    reward:float


class IdentificationAgentOutput(BaseModel):
    strategy:StrategyIdentification
    estimated:Optional[EstimatedEntryExit]=None
    rr_profile:Optional[RiskRewardProfile]=None


class EntryAgentOutput(BaseModel):
    strategy_status: StrategyIntegrityStatus
    actions: Optional[EntryActions]=None


class ManagementAgentOutput(BaseModel):
    strategy_status: StrategyIntegrityStatus
    actions: Optional[ManagementActions]=None


AgentOutput=Union[IdentificationAgentOutput,EntryAgentOutput,ManagementAgentOutput]

__all__=["IdentificationAgentOutput","EntryAgentOutput","ManagementAgentOutput","AgentOutput","EstimatedEntryExit"]