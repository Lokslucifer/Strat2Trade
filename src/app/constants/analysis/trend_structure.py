from enum import Enum

class Trend(str, Enum):
    """Enum representing trading strategies."""
    UPTREND= "UPTREND"
    DOWNTREND = "DOWNTREND"
    RANGE_BOUND = "RANGE_BOUND"
    CONSOLIDATED="CONSOLIDATED"

class Bias(str, Enum):
    """Enum representing trading strategies."""
    UPWARD= "UPWARD"
    DOWNWARD = "DOWNWARD"
    SIDEWAYS = "SIDEWAYS"