from enum import Enum

class OrderValidity(str, Enum):
    """Enum representing the validity period of an order."""
    DAY = "DAY"
    GTC="GTC"
    GTT = "GTT"
    IOC="IOC"