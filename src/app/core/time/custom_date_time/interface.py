from datetime import datetime
import time
import pytz
from datetime import timedelta
from abc import ABC,abstractmethod

class CustomDateTime(ABC):

    @abstractmethod
    def now(self)->datetime:
        """Return the custom datetime"""
        pass

    @abstractmethod
    def has_ended(self)->bool:
        pass

    @abstractmethod
    def is_simulated(self)->bool:
        pass

    @abstractmethod
    def set_speed(self, speed_factor:float)->None:
        """Update the speed factor and recalibrate base time"""
        pass

    @abstractmethod
    def sleep(self, timeval:float)->float:
        """Return Sleep duration adjusted by the speed factor"""
        pass

    @abstractmethod 
    def pause(self)->None:
        """Pause the custom time progression"""
        pass

    @abstractmethod
    def resume(self)->None:
        """Resume the simulated time progression"""
        pass

    @abstractmethod
    def wrapped_pause_resume(self,func,*args,**kwargs):
        pass
   

