from pydantic import BaseModel, Field
from typing import Optional, Dict,List
from poc.strategy import Strategy


class WithReasoning(BaseModel):
    """Base class for agent-generated outputs that require justification."""
    reasoning: str


# =========================
# Identification Phase
# =========================

class StrategyIdentification(WithReasoning):
    strategy_id: Optional[int] = None
    confidence_score: float = Field(..., ge=0, le=1)

class ExitTrigger(WithReasoning):
    stop_loss: float
    take_profit: float


# class EstimatedEntryExit(WithReasoning):
#     entry_price: float = Field(
#         ..., description="Price at which the position should be opened"
#     )
#     take_profit: float = Field(
#         ..., description="Price where profit should be booked"
#     )
#     stop_loss: float = Field(
#         ..., description="Price where strategy becomes invalid"
#     )

class IdentificationContext(BaseModel):
    features:dict
    current_price:float
    strategies:List[Strategy]

class IdentificationAgentState(BaseModel):
    context: IdentificationContext
    strategy_analysis: Optional[StrategyIdentification]=None
    exit_trigger: Optional[ExitTrigger]=None




# =========================
# Management Phase
# =========================

class ManagementContext(BaseModel):
    features:dict
    entry_price: float
    current_price: float
    stop_loss: float
    take_profit: float
    bars_held: int
    unrealized_pnl: float
    strategy: Strategy


class StrategyIntegrityStatus(WithReasoning):
    is_intact: bool


class ManagementAgentState(BaseModel):
    context: ManagementContext
    strategy_status: Optional[StrategyIntegrityStatus]=None
    exit_trigger: Optional[ExitTrigger] = None

from pydantic import BaseModel, Field
from typing import Optional


# =========================
# Identification Boundary
# =========================

class IdentificationAgentOutput(BaseModel):
    """
    Output of the strategy identification + estimation agent.
    This is a boundary contract, NOT agent state.
    """

    strategy_id: Optional[int] = Field(
        None, description="Selected strategy identifier, or null if no setup"
    )

    confidence_score: float = Field(
        ..., ge=0, le=1, description="Confidence in the identified setup"
    )

    stop_loss: Optional[float] = Field(
        None, description="Updated stop-loss if action requires it"
    )

    take_profit: Optional[float] = Field(
        None, description="Updated take-profit if action requires it"
    )

    reasoning: str = Field(
        ..., description="Justification for strategy selection or rejection"
    )


# =========================
# Management Boundary
# =========================

class ManagementAgentOutput(BaseModel):
    """
    Output of the position management agent.
    Represents a management DECISION, not state.
    """

    is_intact: bool = Field(
        ..., description="Whether the strategy thesis is still valid"
    )


    stop_loss: Optional[float] = Field(
        None, description="Updated stop-loss if action requires it"
    )

    take_profit: Optional[float] = Field(
        None, description="Updated take-profit if action requires it"
    )

    reasoning: str = Field(
        ..., description="Justification for the management decision"
    )



