from pydantic import BaseModel, StrictInt, field_validator, model_validator
from typing import Optional
from constants.market import Exchange, Segment,ExposureSide
from constants.order import Side

class BrokerPlaceOCOTriggerRequest(BaseModel):
    symbol: str
    exchange: Exchange
    segment: Segment
    exposure_side:ExposureSide
    side: Side
    quantity: StrictInt

    # trigger_price: Optional[StrictInt] = None
    stop_loss: StrictInt
    take_profit: StrictInt

    @field_validator("quantity")
    @classmethod
    def validate_quantity(cls, v):
        if v <= 0:
            raise ValueError("quantity must be > 0")
        return v

    @field_validator("stop_loss", "take_profit")
    @classmethod
    def validate_prices(cls, v):
        if v is not None and v <= 0:
            raise ValueError("price must be > 0")
        return v

    
    @model_validator(mode="after")
    def validate_trigger_logic(self):
        if self.stop_loss is None or self.take_profit is None:
            raise ValueError(
                "For OCO Trigger, BOTH stop_loss and take_profit must be provided"
            )

        # # 2️⃣ GTT vs OCO mutual exclusion
        # # is_gtt = self.trigger_price is not None
        # is_oco = self.stop_loss is not None or self.take_profit is not None

        # if is_gtt and is_oco:
        #     raise ValueError(
        #         "Invalid Trigger request contain both trigger_price and stop_loss/take_profit"
        #     )
        
        # if not is_gtt and not is_oco:
        #     raise ValueError(
        #         "Invalid Trigger request:Dont contain valid prices such as trigger price, or(stoploss  and takeprofit)"
        #     )


        # # 3️⃣ OCO modification must be atomic
        # if is_oco:

        return self


class BrokerModifyOCOTriggerRequest(BaseModel):
    trigger_id: str
    quantity: Optional[StrictInt] = None
    trigger_price: Optional[StrictInt] = None
    stop_loss: Optional[StrictInt] = None
    take_profit: Optional[StrictInt] = None

    @field_validator("quantity")
    @classmethod
    def validate_quantity(cls, v):
        if v is not None and v <= 0:
            raise ValueError("quantity must be > 0")
        return v

    @field_validator("stop_loss", "take_profit")
    @classmethod
    def validate_prices(cls, v):
        if v is not None and v <= 0:
            raise ValueError("price must be > 0")
        return v

    @model_validator(mode="after")
    def validate_modify_logic(self):
        # 1️⃣ At least one modification
        if (
            self.quantity is None
            and self.stop_loss is None
            and self.take_profit is None
        ):
            raise ValueError("At least one field must be modified")

        # 2️⃣ GTT vs OCO mutual exclusion
        # modifying_gtt = self.trigger_price is not None
        modifying_oco = self.stop_loss is not None or self.take_profit is not None

        # if modifying_gtt and modifying_oco:
        #     raise ValueError(
        #         "Cannot modify trigger_price together with stop_loss/take_profit"
        #     )

        # 3️⃣ OCO modification must be atomic
        if modifying_oco:
            if self.stop_loss is None or self.take_profit is None:
                raise ValueError(
                    "For OCO modification, BOTH stop_loss and take_profit must be provided"
                )

        return self


class BrokerCancelTriggerRequest(BaseModel):
    trigger_id: str


