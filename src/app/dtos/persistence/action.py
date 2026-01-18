from dataclasses import dataclass
from typing import Optional
from constants.agent import ActionStatus
from models.memory.snapshot.transition_snapshot import TransitionSnapshot
from datetime import datetime

@dataclass
class UpdateActionRecordDTO:
    status:Optional[ActionStatus]=None
    transition:Optional[TransitionSnapshot]=None
    error_msg:Optional[str]=None
    

    completed_session_id:Optional[int]=None
    completed_at:Optional[datetime]=None



__all__=["UpdateActionRecordDTO"]