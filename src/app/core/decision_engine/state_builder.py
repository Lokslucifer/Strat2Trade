# =========================
# CHANGED / FINAL STATE BUILDER ONLY
# =========================
from typing import Dict, List, Optional
from dataclasses import dataclass
from datetime import datetime
import pandas as pd

# -------------------------
# External / Domain Imports
# -------------------------
from repository.containers import AllDBContainer
from repository.base import DBManagerInterface
from data_fetcher.market import MarketDataFetcher
from broker.interface import BrokerInterface

from constants.agent import TimeFrameLevel
from constants.market import TimeInterval
from constants.raw_data import AVAILABLE_INDICATORS

from models.domain import (
    TradePosition,
    WatchItem,
    WatchList,
    Strategy,
    NormalOrder,
    OCOTrigger,
    DiscretionaryOrderRequest,
)

from models.memory import SessionSnapshot, ActionRecord
from models.llm_state import *
from core.time import Clock


class ContextBuilder:
    """
    Assembles FACTS only.
    No analysis.
    No decisions.
    No reconciliation.
    """

    def __init__(
        self,
        db_manager:DBManagerInterface,
        db: AllDBContainer,
        data_fetcher: MarketDataFetcher,
        broker: BrokerInterface,
    ):
        self.db_manager=db_manager
        self.db = db
        self.data_fetcher = data_fetcher
        self.broker = broker



  

    def build_context_for_strategy_identifier(
        self,
        watch_item: WatchItem,
        watch_list: WatchList,
        strategies: List[Strategy],
    ) -> StrategyIdentificationContext:
        
        instrument = self._build_instrument_config(watch_item, watch_list)
        market = self._assemble_market_snapshot(instrument)

        return StrategyIdentificationContext(
            instrument=instrument,
            market=market,
            available_strategies=strategies,
            fetched_at=Clock.now(),
        )

    def _assemble_market_snapshot(
        self,
        instrument: InstrumentContext,
    ) -> MarketSnapshot:

        watch_item = instrument.watch_item
        tf = instrument.timeframe_mapping
        higher_time_interval=tf[TimeFrameLevel.HIGHER]
        primary_time_interval=tf[TimeFrameLevel.PRIMARY]
        lower_time_internal=tf[TimeFrameLevel.LOWER]

        symbol = watch_item.symbol
        exchange = watch_item.exchange
        segment = watch_item.segment

        ohlcv = {
            TimeFrameLevel.HIGHER: self.data_fetcher.get_candle_data(
                symbol, exchange, segment, higher_time_interval, 30
            ),
            TimeFrameLevel.PRIMARY: self.data_fetcher.get_candle_data(
                symbol, exchange, segment, primary_time_interval, 30
            ),
            TimeFrameLevel.LOWER: self.data_fetcher.get_candle_data(
                symbol, exchange, segment, lower_time_internal, 30
            ),
        }

        indicators = {
            TimeFrameLevel.HIGHER: self.data_fetcher.get_indicators(
                symbol, exchange, segment, higher_time_interval, AVAILABLE_INDICATORS, 30
            ),
            TimeFrameLevel.PRIMARY: self.data_fetcher.get_indicators(
                symbol, exchange, segment, primary_time_interval, AVAILABLE_INDICATORS, 30
            ),
            TimeFrameLevel.LOWER: self.data_fetcher.get_indicators(
                symbol, exchange, segment, lower_time_internal, AVAILABLE_INDICATORS, 30
            ),
        }

        last_traded_price = self.data_fetcher.get_realtime_price(
            symbol=symbol,
            exchange=exchange,
            segment=segment,
        )

        # PRIMARY TF last-point indicators only
        last_point_indicators = (
            indicators[TimeFrameLevel.PRIMARY]
            .tail(1)
            .iloc[0]
            .to_dict()
        )

        return MarketSnapshot(
            raw=MarketRawContext(
                ohlcv=ohlcv,
                indicators=indicators,
            ),
            last_traded_price=last_traded_price,
            last_point_indicators=last_point_indicators,
        )

    # -------------------------------------------------
    # Instrument Config
    # -------------------------------------------------

    def _build_instrument_config(
        self,
        watch_item: WatchItem,
        watch_list: WatchList,
    ) -> InstrumentContext:
        return InstrumentContext(
            watch_item=watch_item,
            timeframe_mapping=watch_list.time_frame_mapping,
        )

    # -------------------------------------------------
    # Trade Position State
    # -------------------------------------------------

    def _build_trade_position_state(
        self,
        trade_position: TradePosition,
    ) -> TradePositionContext:

        with self.db_context.transaction() as cursor:
            strategy = self.db.strategy.get_strategy_by_id(
                trade_position.strategy_id, cursor
            )
            watch_item = self.db.watch_item.get_watch_item_by_id(
                trade_position.watch_item_id, cursor
            )

        holding_info = self.broker.get_holdings_info_by_symbol_segment_exchange(
            symbol=watch_item.symbol,
            segment=watch_item.segment,
            exchange=watch_item.exchange,
        )

        return TradePositionContext(
            holding=holding_info,
            trade_position=trade_position,
            active_strategy=strategy,
        )

    # -------------------------------------------------
    # Execution Lifecycle State (read-only)
    # -------------------------------------------------

    def _build_execution_lifecycle_state(
        self,
        trade_position: TradePosition,
    ) -> ExecutionContext:

        with self.db_context.transaction() as cursor:
            active = ExecutionActive(
                order=self.db.normal_order.find_one_active_order_by_trade_position_id(
                    trade_position.id, cursor
                ),
                trigger=self.db.trigger.find_one_active_trigger_by_trade_position_id(
                    trade_position.id, cursor
                ),
                dr_request=self.db.discretionary_order_request.find_one_active_discretionary_request_by_trade_position_id(
                    trade_position.id, cursor
                ),
            )

            completed = ExecutionCompleted(
                orders=self.db.normal_order.find_all_completed_orders_by_trade_position_and_session_id(
                    trade_position.id, trade_position.session_id, cursor
                ),
                actions=self.db.action_record.find_all_completed_actions_by_trade_position_and_session_id(
                    trade_position.id, trade_position.session_id, cursor
                ),
                triggers=self.db.trigger.find_all_completed_triggers_by_trade_position_and_session_id(
                    trade_position.id, trade_position.session_id, cursor
                ),
                dr_requests=self.db.discretionary_order_request.find_all_completed_discretionary_requests_by_trade_position_and_session_id(
                    trade_position.id, trade_position.session_id
                ),
            )

            last_session = self.db.session_snapshot.get_snapshot_by_trade_position_and_session_id(
                trade_position.id, trade_position.session_id, cursor
            )

        return ExecutionContext(
            active=active,
            completed=completed,
            last_session=last_session,
        )

    # -------------------------------------------------
    # Decision Context Builders
    # -------------------------------------------------

    def _build_trade_management_context(
        self,
        trade_position: TradePosition,
    ) -> TradeManagementDecisionContext:

        with self.db_context.transaction() as cursor:
            watch_item = self.db.watch_item.get_watch_item_by_id(
                trade_position.watch_item_id, cursor
            )
            watch_list = self.db.watch_list.get_watch_list_by_id(
                trade_position.watch_list_id, cursor
            )

        instrument = self._build_instrument_config(watch_item, watch_list)
        market = self._assemble_market_snapshot(instrument)
        position = self._build_trade_position_state(trade_position)
        execution = self._build_execution_lifecycle_state(trade_position)

        return TradeManagementDecisionContext(
            instrument=instrument,
            market=market,
            position=position,
            execution=execution,
            fetched_at=Clock.now(),
        )


    # -------------------------------------------------
    # Public APIs
    # -------------------------------------------------

    def build_state_for_entry(self, trade_position: TradePosition) -> BaseAgentState:
        context = self._build_trade_management_context(trade_position)
        return BaseAgentState(context=context)

    def build_state_for_management(self, trade_position: TradePosition) -> BaseAgentState:
        context = self._build_trade_management_context(trade_position)
        return BaseAgentState(context=context)

