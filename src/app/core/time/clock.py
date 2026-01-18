from datetime import datetime
from core.time.time_zone import TZ




def _default_now():

    return datetime.now(TZ)


class Clock:
    # now is just a callable, replaceable at runtime
    now = staticmethod(_default_now)



