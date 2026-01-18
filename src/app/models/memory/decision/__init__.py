from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, Union,List



from constants.agent import Actor
from constants.llm_engine import ModuleName
from datetime import datetime
from core.time import Clock
from constants.agent import TradePositionState,DecisionStatus


# ===============================
# AI / Human Reasoning Components
# ===============================



@dataclass
class AIInference:
    """Represents a single reasoning step or insight by the AI."""
    module_name: ModuleName
    inference: str
    reasoning: str


@dataclass
class AIDecision:
    """Represents an AI decision derived from reasoning inferences."""
 
    inferences: List[AIInference] = field(default_factory=list)


@dataclass
class ExternalDecision:
    """Represents an external actor decision (human or non-AI system)."""
    reasoning: str


@dataclass
class DecisionRecord:
    """Identifies who made the decision and its associated cost."""

    actor: Actor          # AI / HUMAN / SYSTEM

    decision_info: Union[AIDecision, ExternalDecision]
    status:DecisionStatus
    # state:TradePositionState
    trade_position_id:int
    session_id:int
    expiry:datetime
    # decision_type:DecisionType
    #(HUMANINTERVENTION,UNKNOWN,ENTRY,MANAGEMENT,EXIT,DR_EXECUTION)

    id: Optional[int]=None
    tag:Optional[str]=None
    created_at: datetime = field(default_factory=lambda: Clock.now())