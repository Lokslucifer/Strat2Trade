from abc import ABC, abstractmethod
from typing import Any, Dict
import pandas as pd
import datetime 
from constants.market import Exchange,Segment,TimeInterval
class OHLCVDataFetcherInterface(ABC):
    """
    Abstract base class for fetching market data.
    Implementations: ZerodhaFetcher, YFinanceFetcher, etc.
    """
    @abstractmethod
    def authenticate(self):
        pass

    @abstractmethod
    def get_provider_name(self)->str:
        pass

    @abstractmethod
    def get_candle_data(self, symbol: str,exchange:Exchange,segment:Segment, start: datetime.datetime, end: datetime.datetime, interval:TimeInterval ) -> pd.DataFrame:
        """
        Fetch historical OHLC data for a given symbol.
        Args:
            symbol: Stock symbol (e.g., 'TCS')
            exchange:Stock Exchange('NSE','BSE')
            Segment:Type of Commodity(EQ,INDEX,FUT,)
            start: Start date (YYYY-MM-DD)
            end: End date (YYYY-MM-DD)
            interval: Time interval ('15m','30m','1h','4h','1d')
        Returns:
            DataFrame with OHLCV data.
        """
        pass

    @abstractmethod
    def get_realtime_price(self, symbol: str,exchange:Exchange,segment:Segment) -> float:
        """
        Fetch latest real-time price.
        Args:
            symbol: Stock symbol (e.g., 'TCS')
            exchange:Stock Exchange('NSE','BSE')
            Segment:Type of (EQ,INDEX,FUT,)
        Returns:
            Last traded price as float.
            
        """
        pass

    @abstractmethod
    def get_realtime_candle_data(self, symbol: str,exchange:Exchange,segment:Segment) -> Dict[str,Any]:
        pass




