from datetime import datetime,timedelta
from typing import Optional
import time
import pytz
import asyncio
import inspect
from datetime import timedelta
from core.time.custom_date_time.interface import CustomDateTime
from core.time.time_zone import TZ

class RealDateTime(CustomDateTime):
    def __init__(self):
        pass

    def now(self)->datetime:
        """Return the simulated current time based on speed factor"""
        return datetime.now(TZ)
    
    def is_simulated(self)->bool:
        return False
    
    def has_ended(self)->bool:
        return False

      
    def set_speed(self, speed_factor)->None:
        """Update the speed factor and recalibrate base time"""
        pass

    def sleep(self, timeval:float)->float:
        """Sleep for a duration adjusted by the speed factor"""
        return timeval

    def pause(self)->None:
        """Pause the simulated time progression"""
        pass
    
    def resume(self)->None:
        """Resume the simulated time progression"""
        pass

    def wrapped_pause_resume(self,func, *args, **kwargs):
        """Wrap any function (sync or async) with pause/resume of simulated time."""
        
        self.pause()
        try:
            if inspect.iscoroutinefunction(func):
                # Async function, need to run it in an event loop
                result = asyncio.run(func(*args, **kwargs))
            else:
                # Regular synchronous function
                result = func(*args, **kwargs)
        finally:
            self.resume()
            print(f"Resumed simulated time at {self.now()}")
        
        return result



    

