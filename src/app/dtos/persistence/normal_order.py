from dataclasses import dataclass,Field
from typing import Optional,List
from datetime import datetime
from constants.order import OrderStatus,OrderType
from core.time import Clock


@dataclass
class UpdateNormalOrderDTO:

    broker_transaction_id: Optional[str]=None

    quantity:Optional[int]=None
    order_type:Optional[OrderType]=None
    limit_price:Optional[float]=None
    stop_price:Optional[float]=None


    status:Optional[OrderStatus]=None
    avg_traded_price:Optional[float]=None
    realized_pnl_capital:Optional[float]=None
    realized_pnl_percentage:Optional[float]=None

    completed_session_id:Optional[int]=None
    completed_at:Optional[datetime]=None

    error_msg:Optional[str]=None


__all__=["UpdateNormalOrderDTO"]