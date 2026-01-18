from enum import Enum
from constants.order import OrderStatus,OrderValidity,OrderType,Side
from constants.market import Segment,Exchange
from errors.errors import InternalInvalidInputError
class FyersAction(int,Enum):
    BUY = 1
    SELL = -1


class FyersOrderType(int,Enum):
    LIMIT = 1
    MARKET = 2
    STOP = 3
    STOP_LIMIT = 4

class FyersOrderStatus(int,Enum):
    CANCELLED=1
    TRADED=2
    TRANSIT=4
    REJECTED=5
    PENDING=6
    EXPIRED=7


class FyersSegment(str, Enum):
    EQUITY = "EQ"
    FUTURES = "FUT"
    BONDS = "BD"
  

class FyersExchange(str, Enum):
    NSE = "NSE"
    BSE = "BSE"


class FyersOrderValidity(str,Enum):
    DAY="DAY"
    IOC="IOC"
    GTT="GTT"
    GTC="GTC"


ORDER_STATUS_MAP = {
    FyersOrderStatus.CANCELLED: OrderStatus.CANCELED,
    FyersOrderStatus.TRADED: OrderStatus.EXECUTED,  # Partial handled separately
    FyersOrderStatus.REJECTED: OrderStatus.REJECTED,
    FyersOrderStatus.EXPIRED: OrderStatus.EXPIRED,
    FyersOrderStatus.PENDING: OrderStatus.PENDING,
    FyersOrderStatus.TRANSIT: OrderStatus.TRANSIT
}

# Order Type Mapping
ORDER_TYPE_MAP = {
    FyersOrderType.LIMIT: OrderType.LIMIT,
    FyersOrderType.MARKET: OrderType.MARKET,
    FyersOrderType.STOP: OrderType.STOP,
    FyersOrderType.STOP_LIMIT: OrderType.STOP_LIMIT
}
ORDER_TYPE_MAP_REV = {v: k for k, v in ORDER_TYPE_MAP.items()}

# Segment Mapping
SEGMENT_MAP = {
    FyersSegment.EQUITY: Segment.EQUITY,
    FyersSegment.BONDS: Segment.BONDS,
    FyersSegment.FUTURES: Segment.FUTURES
}
SEGMENT_MAP_REV = {v: k for k, v in SEGMENT_MAP.items()}

# Exchange Mapping
EXCHANGE_MAP = {
    FyersExchange.NSE: Exchange.NSE,
    FyersExchange.BSE: Exchange.BSE
}
EXCHANGE_MAP_REV = {v: k for k, v in EXCHANGE_MAP.items()}

# Side Mapping
SIDE_MAP = {
    FyersAction.BUY: Side.BUY,
    FyersAction.SELL: Side.SELL
}
SIDE_MAP_REV = {v: k for k, v in SIDE_MAP.items()}

# Order Validity Mapping
ORDER_VALIDITY_MAP = {
    FyersOrderValidity.DAY: OrderValidity.DAY,
    FyersOrderValidity.GTT:OrderValidity.GTT,
    FyersOrderValidity.IOC: OrderValidity.IOC,
    FyersOrderValidity.GTC:OrderValidity.GTC

}
ORDER_VALIDITY_MAP_REV = {v: k for k, v in ORDER_VALIDITY_MAP.items()}

class FyersEnumMapper:
    """
    maps between broker-specific codes to your internal enums

    """

    def _order_status_mapping(self, order_status: int, remaining_quantity: int) -> OrderStatus:
        if order_status == FyersOrderStatus.TRADED and remaining_quantity != 0:
            return OrderStatus.PARTIAL_FILLED
        if order_status in ORDER_STATUS_MAP:
            return ORDER_STATUS_MAP[order_status]
        raise InternalInvalidInputError("Fyers Order status mapping",f"Unknown status code {order_status}")


    def _order_type_mapping(self, order_type: int) -> OrderType:
        if order_type not in ORDER_TYPE_MAP:
            raise InternalInvalidInputError("Fyers Order Type mapping",f"Unknown order type code {order_type}")
        return ORDER_TYPE_MAP[order_type]

    def _order_type_reverse_mapping(self, order_type: OrderType) -> int:
        if order_type not in ORDER_TYPE_MAP_REV:
            raise InternalInvalidInputError("Fyers Order Type mapping",f"Unknown order type code {order_type}")
        return ORDER_TYPE_MAP_REV[order_type].value

    def _segment_mapping(self, segment: str) -> Segment:
        if segment not in SEGMENT_MAP:
            raise InternalInvalidInputError("Fyers Order segment mapping",f"Unknown segment code {segment}")
        return SEGMENT_MAP[segment]

    def _segment_reverse_mapping(self, segment: Segment) -> str:
        if segment not in SEGMENT_MAP_REV:
            raise InternalInvalidInputError("Fyers Order segment reverse mapping",f"Unknown segment code {segment}")
        return SEGMENT_MAP_REV[segment].value

    def _exchange_mapping(self, exchange: str) -> Exchange:
        if exchange not in EXCHANGE_MAP:
            raise InternalInvalidInputError("Fyers Order exchange mapping",f"Unknown exchange code {exchange}")
        return EXCHANGE_MAP[exchange]

    def _exchange_reverse_mapping(self, exchange: Exchange) ->str:
        if exchange not in EXCHANGE_MAP_REV:
            raise InternalInvalidInputError("Fyers Order exchange reverse mapping",f"Unknown exchange code {exchange}")
        return EXCHANGE_MAP_REV[exchange].value

    def _order_side_mapping(self, side: int) -> Side:
        if side not in SIDE_MAP:
            raise InternalInvalidInputError("Fyers Order side mapping",f"Unknown side code {side}")
        return SIDE_MAP[side]

    def _order_side_reverse_mapping(self, side: Side) -> int:
        if side not in SIDE_MAP_REV:
            raise InternalInvalidInputError("Fyers Order side reverse mapping",f"Unknown side code {side}")
        return SIDE_MAP_REV[side].value

    def _order_validity_mapping(self, order_validity: str) -> OrderValidity:
        if order_validity not in ORDER_VALIDITY_MAP:
            raise InternalInvalidInputError("Fyers Order validity mapping",f"Unknown Validity code {order_validity}")
        return ORDER_VALIDITY_MAP[order_validity]

    def _order_validity_reverse_mapping(self, validity: OrderValidity) -> str:
        if validity not in ORDER_VALIDITY_MAP_REV:
            raise InternalInvalidInputError("Fyers Order Validity Reverse mapping",f"Unknown Validity code {validity}")
        return ORDER_VALIDITY_MAP_REV[validity].value

