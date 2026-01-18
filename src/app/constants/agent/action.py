from enum import Enum

class ActionType(str,Enum):
    PLACE="PLACE"
    CANCEL="CANCEL"
    UPDATE="UPDATE"

class ActionStatus(str,Enum):
    SUCCESS="SUCCESS"
    PENDING="PENDING"
    INPROGRESS="INPROGRESS"
    FAILURE="FAILURE"
    SKIPPED="SKIPPED"

__all__=["ActionType","ActionStatus"]




