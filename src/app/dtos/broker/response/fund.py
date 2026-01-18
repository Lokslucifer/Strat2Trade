from pydantic import BaseModel, StrictInt


class BrokerFundInfo(BaseModel):
    available_balance:StrictInt
    reserved_balance:StrictInt
    receivable_balance:StrictInt

__all__=["BrokerFundInfo"]