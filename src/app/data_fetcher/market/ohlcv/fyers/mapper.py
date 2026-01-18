from enum import Enum
from constants.market import Segment,Exchange
from errors.errors import InternalInvalidInputError


class FyersSegment(str, Enum):
    EQUITY = "EQ"
    FUTURES = "FUT"
    BONDS = "BD"

class FyersExchange(str, Enum):
    NSE = "NSE"
    BSE = "BSE"

# Exchange Mapping
EXCHANGE_MAP = {
    Exchange.NSE:FyersExchange.NSE,
    Exchange.BSE:FyersExchange.BSE
}

# Segment Mapping
SEGMENT_MAP = {
    Segment.EQUITY:FyersSegment.EQUITY,
    Segment.BONDS:FyersSegment.BONDS,
    Segment.FUTURES:FyersSegment.FUTURES
}


class FyersEnumMapper:
    """
    maps between External Data provider-specific codes to your internal enums

    """
    @staticmethod
    def _segment_mapping(segment: Segment) -> str:
        if segment not in SEGMENT_MAP:
            raise InternalInvalidInputError("Fyers Order segment mapping",f"Unknown segment code {segment}")
        return SEGMENT_MAP[segment].value
    @staticmethod
    def _exchange_mapping(exchange: Exchange) ->str:
        if exchange not in EXCHANGE_MAP:
            raise InternalInvalidInputError("Fyers Order exchange mapping",f"Unknown exchange code {exchange}")
        return EXCHANGE_MAP[exchange].value



