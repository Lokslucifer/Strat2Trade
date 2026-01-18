from enum import Enum

class DecisionStatus(str,Enum):
    PENDING="PENDING"
    INPROGRESS="INPROGRESS"
    SUCCESS="SUCCESS"
    FAILURE="FAILURE"
    EXPIRED="EXPIRED"
     
class Actor(str, Enum):
    HUMAN = "HUMAN"
    AI = "AI"
    SYSTEM = "SYSTEM"

class DecisionIntent(str,Enum):
    """
    Decision Intent->Reasoning Behind the Decision

    """
    ENTRY="ENTRY"
    SCALE_IN="SCALE_IN"
    SCALE_OUT="SCALE_OUT"
    EXIT="EXIT"
    DR_EXECUTION="DR_EXECUTION"
    SYSTEM_REVERT="SYSTEM_REVERT" #Changes by system to human decision
    UNKNOWN="UNKNOWN" #Changes  by humans to system decision




__all__ = ["DecisionStatus","Actor","DecisionIntent"]
