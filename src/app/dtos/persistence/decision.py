from dataclasses import dataclass
from typing import Optional
from constants.agent import DecisionStatus
from models.memory.snapshot.transition_snapshot import TransitionSnapshot
from datetime import datetime

@dataclass
class UpdateDecisionRecordDTO:
    status:Optional[DecisionStatus]=None
