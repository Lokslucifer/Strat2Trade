from enum import Enum

class Exchange(str, Enum):
    """Enum representing the market segment for trading."""
    NSE = "NSE"
    BSE = "BSE"
    
__all__=["Exchange"]