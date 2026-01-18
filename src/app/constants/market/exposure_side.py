from enum import Enum


class ExposureSide(str, Enum):
    """Enum representing the Position Side for trading."""
    LONG = "LONG"
    SHORT = "SHORT"