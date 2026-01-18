from enum import Enum

class Intent(str,Enum):
    ENTER="ENTER"
    SCALE_IN="SCALE_IN"
    SCALE_OUT="SCALE_OUT"
    EXIT="EXIT"

# class AgentActionIntent(str,Enum):
    


   

__all__=["Intent"]