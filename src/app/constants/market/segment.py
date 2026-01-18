from enum import Enum

class Segment(str, Enum):
    """Enum representing the market segment for trading."""
    EQUITY = "EQ"
    FUTURES = "FUT"
    BONDS = "BD"

__all__=["Segment"]