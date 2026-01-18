from constants.order import OrderType
from typing import Optional
import math

SLIPPAGE_PCT = 0.5


def calculate_buy_slipped_entry_price(
    order_type:OrderType,
    limit_price:Optional[float],
    stop_price:Optional[float],
    market_price: float
) -> float:
    entry_price = (
        limit_price
        if order_type in (OrderType.LIMIT, OrderType.STOP_LIMIT)
        else market_price
    )

    slipped_price = entry_price * (1 + SLIPPAGE_PCT / 100)
    slipped_price = math.ceil(slipped_price * 10000) / 10000  # 4-decimal precision
    return slipped_price


def calculate_sell_slipped_exit_price(
    order_type:OrderType,
    limit_price:Optional[float],
    stop_price:Optional[float],
    market_price: float
) -> float:
    entry_price = (
        limit_price
        if order_type in (OrderType.LIMIT, OrderType.STOP_LIMIT)
        else market_price
    )

    slipped_price = entry_price * (1 - SLIPPAGE_PCT / 100)
    slipped_price = math.ceil(slipped_price * 10000) / 10000
    return slipped_price


def rupees_to_paise_floor(amount: float) -> int:
    return math.floor((amount + 1e-9) * 100)

def rupees_to_paise_ceil(amount: float) -> int:
    return math.ceil((amount - 1e-9) * 100)