from constants.market import Currency,ROUNDING_MAP
from config import CONFIG

from decimal import Decimal
import math

currency = CONFIG["currency_config"]["code"]
scale = CONFIG["currency_config"]["scale"]
rounding = ROUNDING_MAP[CONFIG["currency_config"]["rounding"]]

def to_minor(amount_major: float) -> int:
    """
    Convert major currency unit → minor unit
    Neutral, unbiased conversion (NO policy)
    """
    return int(
        (Decimal(str(amount_major)) * scale)
        .quantize(Decimal("1"), rounding=rounding)
    )


def apply_floor_policy(amount_minor: int) -> int:
    return amount_minor

def apply_ceil_policy(amount_minor:float)->int:
    return math.ceil(amount_minor)
    

def to_major(amount_minor: int) -> float:
    return amount_minor / scale