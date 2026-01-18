from enum import Enum

class MarketRegime(str, Enum):
    """Enum representing the market regime for trading."""
    UPTREND = "UPTREND"
    DOWNTREND = "DOWNTREND"
    CONSOLIDATED = "CONSOLIDATED"




__all__=["MarketRegime"]