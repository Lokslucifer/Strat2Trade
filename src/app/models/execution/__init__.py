from dataclasses import dataclass
from typing import Optional
from datetime import datetime
from constants.agent  import Intent
from constants.order import Side,OrderType,OrderValidity
from constants.market import Exchange,Segment,ExposureSide


@dataclass
class PlaceNormalOrderExecutionContext:
    # ------------------------
    # Identity & lineage
    # ------------------------
    order_id: int
    trade_position_id: int
    session_id: int

    # ------------------------
    # Instrument identity
    # ------------------------
    symbol: str
    exchange: str
    segment: str
    order_type: OrderType
    limit_price: int | None
    stop_price: int | None
    validity: OrderValidity
    exposure_side:ExposureSide

    # ------------------------
    # Execution-resolved facts
    # (resolved in pre-exec)
    # ------------------------
    resolved_quantity: int
    resolved_side: Side
    estimated_cost: int

    # ------------------------
    # Risk & reservation
    # ------------------------
    locked_capital: int

    # ------------------------
    # Runtime artifacts
    # ------------------------
    client_order_id: str
    broker_transaction_id: str | None = None


