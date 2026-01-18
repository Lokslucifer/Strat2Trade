# =========================
# CONTEXT & STATE STRUCTURE
# =========================

from dataclasses import dataclass,field
from core.time import Clock
from typing import Dict, Optional, List
from datetime import datetime
import pandas as pd

# ===== Imports from your system =====
from constants.agent import TimeFrameLevel
from constants.market import TimeInterval
from dto.broker import HoldingInfoDTO
from models.domain import (
    Strategy,
    TradePosition,
    WatchItem,
    NormalOrder,
    Trigger,
    DiscretionaryOrderRequest,
)
from models.memory import SessionSnapshot, ActionRecord


# =========================
# 1. RAW MARKET STATE (FACTS)
# =========================

@dataclass(frozen=True)
class MarketRawContext:
    """
    Immutable raw market facts.
    DataFrames must be treated as read-only.
    """
    ohlcv: Dict[TimeFrameLevel, pd.DataFrame]
    indicators: Dict[TimeFrameLevel, pd.DataFrame]


# =========================
# 2. MARKET SNAPSHOT (NOW)
# =========================

@dataclass(frozen=True)
class MarketPointIndicators:
    """
    Minimal last-point indicators.
    Only single-value, frequently used indicators.
    """
    rsi: Optional[float] = None
    atr: Optional[float] = None
    volatility: Optional[float] = None
    volume: Optional[float] = None


@dataclass(frozen=True)
class MarketSnapshot:
    """
    What is true RIGHT NOW.
    """
    raw: MarketRawContext
    last_traded_price: float
    # last_indicators: MarketPointIndicators
    last_point_indicators:Dict[str,float]
    fetched_at: datetime = field(default_factory=lambda: Clock.now())



# =========================
# 3. POSITION / PORTFOLIO STATE
# =========================

@dataclass(frozen=True)
class TradePositionContext:
    """
    Portfolio and position facts.
    """
 
    holding: Optional[HoldingInfoDTO]
    trade_position: TradePosition
    active_strategy: Strategy

@dataclass(frozen=True)
class InstrumentContext:
    """
    Instrument identity + timeframe configuration.
    """
    watch_item: WatchItem
    timeframe_mapping: Dict[TimeFrameLevel,TimeInterval]



# =========================
# 4. INTERNAL SYSTEM STATE
# =========================

@dataclass(frozen=True)
class ExecutionActive:
    order: Optional[NormalOrder]
    trigger: Optional[Trigger]
    dr_request: Optional[DiscretionaryOrderRequest]


@dataclass(frozen=True)
class ExecutionCompleted:
    orders: List[NormalOrder]
    actions: List[ActionRecord]
    triggers: List[Trigger]
    dr_requests: List[DiscretionaryOrderRequest]


@dataclass(frozen=True)
class ExecutionContext:
    """
    Execution lifecycle facts.
    """
    active: ExecutionActive
    completed: ExecutionCompleted
    last_session: SessionSnapshot


# =========================
# 5. FINAL DECISION CONTEXT
# =========================

@dataclass(frozen=True)
class TradeManagementDecisionContext:
    """
    GLOBAL TRUTH.
    Read-only.
    Replayable.
    Passed to agents.
    """
    instrument:InstrumentContext
    market: MarketSnapshot
    position: TradePositionContext
    execution:ExecutionContext
    fetcher_at: datetime = field(default_factory=lambda: Clock.now())

@dataclass(frozen=True)
class StrategyIdentificationContext:
    instrument:InstrumentContext
    market:MarketSnapshot
    strategies:List[Strategy]
    watch_item: WatchItem
    fetcher_at: datetime = field(default_factory=lambda: Clock.now())

