from enum import Enum

class OHLCV(str,Enum):
    OPEN="Open"
    CLOSE="Close"
    HIGH="High"
    LOW="Low"
    VOLUME="Volume"
    TIME="Time"