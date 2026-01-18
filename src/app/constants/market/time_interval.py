from enum import Enum

class TimeInterval(str,Enum):
    MIN_1="1m"
    MIN_5="5m"
    MIN_15="15m"
    MIN_30="30m"
    HOUR_1="1h"
    HOUR_4="4h"
    DAY_1="1d"
    WEEK_1="7d"
    MONTH_1="30d"

__all__=["TimeInterval"]