from dataclasses import dataclass
from typing import Optional


@dataclass
class UpdateStrategyDTO:
 
    name:Optional[str]=None
    overview:Optional[str]=None
    identification_rule:Optional[str]=None
    enter_rule:Optional[str]=None
    scale_in_rule:Optional[str]=None
    scale_out_rule:Optional[str]=None
    exit_rule:Optional[str]=None


    usage_count:Optional[int]=None




__all__=["UpdateStrategyDTO"]