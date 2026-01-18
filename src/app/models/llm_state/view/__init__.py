
from typing import TypedDict
from datetime import datetime

class ActiveDiscretionaryOrderRequestView(TypedDict):
    side:str
    instruction:str
    created_at:datetime
    validity:str
    status:str


class CompletedDiscretionaryOrderRequestView(TypedDict):
    side:str
    instruction:str
    created_at:datetime
    validity:str
    status:str
    completed_at:datetime






