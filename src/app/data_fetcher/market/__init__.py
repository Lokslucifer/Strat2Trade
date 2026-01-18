import pandas as pd
from typing import Any, Dict, List, Optional
from datetime import datetime, timedelta
import numpy as np

from data_fetcher.market.ohlcv.interface import OHLCVDataFetcherInterface
from core.time.custom_date_time.interface import CustomDateTime
from constants.market import TimeInterval, Segment, Exchange
from constants.raw_data import OHLCV, IndicatorType
from constants.external import ExternalSource

from data_fetcher.market.indicators import IndicatorCalculator

from errors.errors import *
from core.time import Clock
from utils.logger import logger


class MarketDataFetcher:
    """Fetches OHLCV data, technical indicators, and real-time prices."""

    TIME_DELTA_DAYS = {
        TimeInterval.MIN_1: 1,
        TimeInterval.MIN_5: 2,
        TimeInterval.MIN_15: 4,
        TimeInterval.MIN_30: 6,
        TimeInterval.HOUR_1: 5,
        TimeInterval.HOUR_4: 10,
        TimeInterval.DAY_1: 180,
        TimeInterval.WEEK_1: 365,
        TimeInterval.MONTH_1: 365
    }

    AGGREGATION_RULES = {
        OHLCV.OPEN: "first",
        OHLCV.HIGH: "max",
        OHLCV.LOW: "min",
        OHLCV.CLOSE: "last",
        OHLCV.VOLUME: "sum"
    }

    def __init__(self, ohlcv_fetcher: OHLCVDataFetcherInterface):
        """
        Initialize market data fetcher.

        Args:
            ohlcv_fetcher: Provider interface for OHLCV data
            custom_datetime: Custom datetime interface for simulation/backtesting
        """
        self.ohlcv_fetcher = ohlcv_fetcher


    def authenticate(self):
        self.ohlcv_fetcher.authenticate()

    # ----------------------------------------------------------------------

    def _get_time_range(self, interval: TimeInterval, cur_time: datetime):
        """
        Determine start, end time and resampling rule based on interval.
        """
        end = cur_time
        days = self.TIME_DELTA_DAYS.get(interval, 0)
        start = end - timedelta(days=days)

        # Correct aggregation rule
        if interval == TimeInterval.WEEK_1:
            agg_by = "W"
        elif interval == TimeInterval.MONTH_1:
            agg_by = "M"
        else:
            agg_by = None

        return start, end, agg_by

    # ----------------------------------------------------------------------

    def get_candle_data(
        self,
        symbol: str,
        exchange: Exchange,
        segment: Segment,
        interval: TimeInterval = TimeInterval.DAY_1,
        numpoints: Optional[int] = None
    ) -> pd.DataFrame:
        """Fetch historical OHLCV candle data."""


        if numpoints is not None and numpoints <= 0:
            raise InternalInvalidInputError(
                "Market Data fetcher candle data",
                "Num points cannot be negative or zero"
            )
        print("logm called")
        logger.debug("get candle data called-in market")

        cur_time = Clock.now()
        start, end, agg_by = self._get_time_range(interval, cur_time)

        fetch_interval = TimeInterval.DAY_1 if agg_by else interval

        try:
            stock_data = self.ohlcv_fetcher.get_candle_data(
                symbol, exchange, segment, start, end, fetch_interval
            )
        except Exception as e:
            source = f"{ExternalSource.DATA_PROVIDER}-{self.ohlcv_fetcher.get_provider_name()}"
            raise ExternalCrashError(
                source=source,
                base_message="Fetching Candle Data",
                message=f"Provider fetch failure: {e}",
            )

        # Validate schema
        required_columns = {
            OHLCV.TIME, OHLCV.OPEN, OHLCV.HIGH, OHLCV.LOW,
            OHLCV.CLOSE, OHLCV.VOLUME
        }

        if not required_columns.issubset(stock_data.columns):
            missing = required_columns - set(stock_data.columns)
            source = f"{ExternalSource.DATA_PROVIDER}-{self.ohlcv_fetcher.get_provider_name()}"
            raise ExternalResponseSchemaInvalidError(
                source=source,
                base_message="Fetching Candle Data",
                message=f"Fetched data missing required columns: {missing}"
            )

        # Handle weekly / monthly resample
        if agg_by:
            stock_data[OHLCV.TIME] = pd.to_datetime(stock_data[OHLCV.TIME])
            stock_data = (
                stock_data
                .set_index(OHLCV.TIME)
                .resample(agg_by)
                .agg(self.AGGREGATION_RULES)
                .dropna()
                .reset_index()
            )

        if numpoints is None:
            return stock_data

        return stock_data.tail(numpoints)

    # ----------------------------------------------------------------------

    def get_indicators(
        self,
        symbol: str,
        exchange: Exchange,
        segment: Segment,
        indicators: List[IndicatorType],
        interval: TimeInterval = TimeInterval.DAY_1,
        numpoints: int = 30,
        include_ohlc: bool = False,
    ) -> pd.DataFrame:
        """Fetch indicator data for a symbol."""

        if numpoints <= 0:
            raise InternalInvalidInputError(
                "Data fetcher Indicator Data",
                "Num points cannot be negative or zero"
            )

        # Need more data to compute indicators safely
        stock_data = self.get_candle_data(
            symbol, exchange, segment,
            interval, numpoints + 50
        )
        print(len(stock_data),"-len")

        stock_data = IndicatorCalculator.compute_indicators(stock_data, indicators)

        if not include_ohlc:
            drop_cols = [
                OHLCV.OPEN, OHLCV.HIGH, OHLCV.LOW,
                OHLCV.CLOSE, OHLCV.VOLUME
            ]
            stock_data = stock_data.drop(
                columns=[c for c in drop_cols if c in stock_data.columns]
            )

        return stock_data.tail(numpoints)

    # ----------------------------------------------------------------------

    def get_realtime_price(self, symbol: str, exchange: Exchange, segment: Segment) -> float:
        """Fetch real-time LTP price."""
        try:
            return self.ohlcv_fetcher.get_realtime_price(symbol, exchange, segment)
        except Exception as e:
            source = f"{ExternalSource.DATA_PROVIDER}-{self.ohlcv_fetcher.get_provider_name()}"
            raise ExternalCrashError(
                source=source,
                base_message="Fetching Real-Time Price",
                message=f"Realtime fetch failure: {e}"
            )
        
    def get_realtime_candle_data(self, symbol: str, exchange: Exchange, segment: Segment) -> dict:
        """Fetch real-time candle data."""
        try:
            return self.ohlcv_fetcher.get_realtime_candle_data(symbol, exchange, segment)
        except Exception as e:
            source = f"{ExternalSource.DATA_PROVIDER}-{self.ohlcv_fetcher.get_provider_name()}"
            raise ExternalCrashError(
                source=source,
                base_message="Fetching Real-Time Candle",
                message=f"Realtime fetch failure: {e}"
            )
