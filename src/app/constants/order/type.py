from enum import Enum

class OrderType(str, Enum):
    """Enum representing the type of order."""
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    STOP = "STOP"
    STOP_LIMIT = "STOP_LIMIT"
    OCO="OCO"