
from models.llm_state.actions.base import DoNothingAction,PositionAction,RiskAction,EntryAction
from typing import Union
from pydantic import BaseModel


class ManagementActions(BaseModel):
    position: Union[DoNothingAction, PositionAction]
    risk: Union[DoNothingAction, RiskAction]

class EntryActions(BaseModel):
    entry: Union[DoNothingAction, EntryAction]
    risk: Union[DoNothingAction, RiskAction]