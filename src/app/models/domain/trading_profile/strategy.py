from dataclasses import dataclass
from typing import Optional
from constants.market import ExposureSide


@dataclass
class Strategy:
 
    name:str
    overview:str
    identification_rule:str
    enter_rule:str
    scale_in_rule:str
    scale_out_rule:str
    exit_rule:str

    exposure_side:ExposureSide

    id:Optional[int]=None
    version:Optional[int]=None

    usage_count:int=0



@dataclass
class WatchListStrategy:
    
    watch_list_id:int
    strategy_id:int

    id:Optional[int]=None

__all__=["Strategy"]