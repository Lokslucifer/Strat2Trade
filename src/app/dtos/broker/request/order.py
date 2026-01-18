from pydantic import BaseModel, StrictInt, field_validator, model_validator,constr
from typing import Optional
from constants.market import Exchange, Segment
from constants.order import Side, OrderType, OrderValidity
from constants.market import ExposureSide

class BrokerPlaceOrderRequest(BaseModel):
    client_order_id: str
    symbol: str
    exchange: Exchange
    segment: Segment
    exposure_side:ExposureSide
    quantity: StrictInt
    side: Side
    order_type: OrderType
    validity: OrderValidity
    limit_price: Optional[StrictInt] = None
    stop_price: Optional[StrictInt] = None

    # -------- Field-level validation --------

    @field_validator("quantity")
    @classmethod
    def validate_quantity(cls, v):
        if v <= 0:
            raise ValueError("quantity must be > 0")
        return v

    @field_validator("limit_price", "stop_price")
    @classmethod
    def validate_price(cls, v):
        if v is not None and v <= 0:
            raise ValueError("price must be > 0")
        return v

    # -------- Cross-field validation --------

    @model_validator(mode="after")
    def validate_order_request(self):
        # LIMIT / STOP_LIMIT → limit_price required
        if self.order_type in (OrderType.LIMIT, OrderType.STOP_LIMIT):
            if self.limit_price is None:
                raise ValueError("LIMIT / STOP_LIMIT order requires limit_price")

        # STOP / STOP_LIMIT → stop_price required
        if self.order_type in (OrderType.STOP, OrderType.STOP_LIMIT):
            if self.stop_price is None:
                raise ValueError("STOP / STOP_LIMIT order requires stop_price")

        # MARKET → no prices allowed
        if self.order_type == OrderType.MARKET:
            if self.limit_price is not None or self.stop_price is not None:
                raise ValueError("MARKET order must not have limit_price or stop_price")

        return self


class BrokerModifyOrderRequest(BaseModel):
    order_id: str
    order_type: OrderType
    quantity: Optional[StrictInt] = None
    limit_price: Optional[StrictInt] = None
    stop_price: Optional[StrictInt] = None

    @field_validator("quantity")
    @classmethod
    def validate_quantity(cls, v):
        if v is not None and v <= 0:
            raise ValueError("quantity must be > 0")
        return v

    @field_validator("limit_price", "stop_price")
    @classmethod
    def validate_price(cls, v):
        if v is not None and v <= 0:
            raise ValueError("price must be > 0")
        return v

    @model_validator(mode="after")
    def at_least_one_field(self):
        if self.quantity is None and self.limit_price is None and self.stop_price is None:
            raise ValueError("At least one field must be modified")
        return self
    
    @model_validator(mode="after")
    def validate_order_request(self):
        # LIMIT / STOP_LIMIT → limit_price required
        if self.order_type in (OrderType.LIMIT, OrderType.STOP_LIMIT):
            if self.limit_price is None:
                raise ValueError("LIMIT / STOP_LIMIT order requires limit_price")

        # STOP / STOP_LIMIT → stop_price required
        if self.order_type in (OrderType.STOP, OrderType.STOP_LIMIT):
            if self.stop_price is None:
                raise ValueError("STOP / STOP_LIMIT order requires stop_price")

        # MARKET → no prices allowed
        if self.order_type == OrderType.MARKET:
            if self.limit_price is not None or self.stop_price is not None:
                raise ValueError("MARKET order must not have limit_price or stop_price")

        return self


class BrokerCancelOrderRequest(BaseModel):
    order_id:str
