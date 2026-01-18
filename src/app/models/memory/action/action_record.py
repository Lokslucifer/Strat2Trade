from __future__ import annotations
from dataclasses import dataclass,field
from typing import Optional
from datetime import datetime

from core.time import Clock

from constants.agent import ActionStatus
from models.memory.action.execution_requests import ActionRequest

from models.memory.snapshot.transition_snapshot import TransitionSnapshot
from constants.agent import Actor


@dataclass
class ActionRecord:
    #Need validate during adding in database
    """Captures metadata for a trading action executed by the agent."""

    request: ActionRequest
    execution_order:int
    decision_record_id: int
    trade_position_id:int
    session_id:int
    
    id: Optional[int]=None
    status: ActionStatus=ActionStatus.PENDING

    error_msg: Optional[str] = None
    transition: Optional[TransitionSnapshot] = field(default_factory=TransitionSnapshot)

    created_at: datetime = field(default_factory=lambda: Clock.now())
    completed_at:Optional[datetime]=None




    # actor:Actor
    #Actors->Entry Agent,Management Agent,Dr request agent

    # session_id:int

    

    # trade_position_id: Optional[int] = None

    # created_session_id:Optional[int]=None
    # completed_session_id:Optional[int]=None





# __all__ = [PlaceNormalOrder,UpdateNormalOrder,CancelNormalOrder,PlaceDiscretionaryOrderRequest,PlaceDiscretionaryOrder,UpdateSpecialOrder,CancelSpecialOrder,PlaceTrigger,UpdateTrigger,CancelTrigger,ActionRecord,TransitionSnapshot]



