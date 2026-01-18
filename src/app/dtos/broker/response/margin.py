from pydantic import BaseModel, StrictInt


class BrokerMarginInfo(BaseModel):
    required_margin:float

__all__=["BrokerMarginInfo"]