from datetime import datetime,timedelta
from typing import Optional
import time
import pytz
from datetime import timedelta
from core.time.custom_date_time.interface import CustomDateTime
import asyncio
import inspect
from core.time.time_zone  import TZ
class SimulatedDateTime(CustomDateTime):

    def __init__(self, start_time:datetime=datetime.now(TZ),end_time:Optional[datetime]=None,speed_factor:float=1.0):

        """Initialize with optional start time and speed factor (1.0 = normal speed)"""

        self.base_time = start_time
        self.end_time=end_time

        self._validate_speed_factor(speed_factor=speed_factor)
        self.speed_factor = speed_factor

        if(self.speed_factor<=0):
            raise ValueError("speed factor cannot be equal to 0 or less than zero")
        
        self._initialize_simulation_state()
        
    
    def _validate_speed_factor(self,speed_factor):
        if(speed_factor<=0):
            raise ValueError("speed factor cannot be equal to 0 or less than zero")
    
    def _initialize_simulation_state(self):
        self.start_epoch = time.time()
        self.is_paused = False
        self.paused_simulated_time = None
        self.paused_real_time = None 
        self.is_over = False

    def _check_simulation_end(self, cur_time):
        if self.end_time is not None:
            if cur_time > self.end_time:
                self.is_over = True
        else:
            if cur_time > datetime.now(TZ):
                self.is_over = True

    def now(self) -> datetime:
        """Return the simulated current time based on speed factor."""
        if self.is_paused:
            cur_time = self.paused_simulated_time
        else:
            elapsed_real_seconds = time.time() - self.start_epoch
            simulated_seconds = elapsed_real_seconds * self.speed_factor
            cur_time = self.base_time + timedelta(seconds=simulated_seconds)
        self._check_simulation_end(cur_time)
        return cur_time

    def is_simulated(self) -> bool:
        return True

    def has_ended(self) -> bool:
        """Update and return whether the simulation has ended."""
        self.now()
        return self.is_over

    

    def set_speed(self, speed_factor)->None:
        """Update the speed factor and recalibrate base time"""
        if not self.is_paused:
            current_simulated_time = self.now()
            self.base_time = current_simulated_time
            self.start_epoch = time.time()
        self.speed_factor = speed_factor

    def sleep(self, timeval:float)->float:
        """Sleep for a duration adjusted by the speed factor"""
        return timeval / self.speed_factor

    def pause(self)->None:
        """Pause the simulated time progression"""
        if not self.is_paused:
            self.paused_simulated_time = self.now()
            self.paused_real_time = time.time()
            self.is_paused = True

    def resume(self)->None:
        """Resume the simulated time progression"""
        if self.is_paused:
            self.base_time = self.paused_simulated_time
            self.start_epoch = time.time()
            self.is_paused = False
            self.paused_simulated_time = None
            self.paused_real_time = None

    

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
        print(result)
        
        return result
