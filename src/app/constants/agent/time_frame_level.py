from enum import Enum

class TimeFrameLevel(str, Enum):
    LOWER = "LOWER"
    PRIMARY = "PRIMARY"
    HIGHER = "HIGHER"
    

__all__=["TimeFrameLevel"]