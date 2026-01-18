from enum import Enum
from datetime import datetime, timedelta

class TimeWindow(str, Enum):
    MIN_5 = "5m"
    MIN_15 = "15m"
    MIN_30 = "30m"
    HOUR_1 = "1h"
    HOUR_4 = "4h"
    HOUR_12 = "12h"
    DAY_1 = "1d"
    DAY_2 = "2d"
    DAY_3 = "3d"


def get_period_date(end: datetime, time_window: TimeWindow):
    """
    Returns (start_date, end_date) for a given time window.
    Supports minutes (m), hours (h), and days (d).
    """

    # accept raw strings as well as enum
    value = time_window.value

    # parse
    try:
        num = int(value[:-1])
        unit = value[-1].lower()
    except Exception:
        raise ValueError(f"Invalid time window format: {value}")

    # compute
    if unit == "m":
        start = end - timedelta(minutes=num)
    elif unit == "h":
        start = end - timedelta(hours=num)
    else:
        start = end - timedelta(days=num)


    return start, end
