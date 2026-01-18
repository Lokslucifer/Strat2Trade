from enum import Enum
from decimal import ROUND_HALF_UP

class Currency(str,Enum):
    INR = "INR"
    USD = "USD"
    BTC = "BTC"

ROUNDING_MAP = {
    "HALF_UP": ROUND_HALF_UP
}