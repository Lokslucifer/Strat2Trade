from enum import Enum
class ExternalSource(str,Enum):
    BROKER="BROKER"
    DATA_PROVIDER="DATA_PROVIDER"
    LLM="LLM"
    

__all__=["ExternalSource"]