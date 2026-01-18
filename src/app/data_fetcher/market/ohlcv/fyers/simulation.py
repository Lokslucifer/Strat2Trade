
from data_fetcher.market.ohlcv.interface import OHLCVDataFetcherInterface

from datetime import timedelta

from errors.handler import handle_external_retryable_error

from constants.market import Exchange,Segment
from constants.market import TimeInterval
from constants.raw_data import OHLCV
from data_fetcher.market.ohlcv.fyers.base import FyerOHLCVFetcherBase
from constants.market import Segment,Exchange

from core.time import Clock
from utils.logger import logger

# Assuming OHLCDataFetcher is a parent class with abstract methods
class FyersOHLCVFetcherSimulated(FyerOHLCVFetcherBase,OHLCVDataFetcherInterface):
    def __init__(self):
        super().__init__()


    
    @handle_external_retryable_error
    def get_realtime_candle_data(self, symbol: str, exchange: Exchange, segment: Segment) -> dict:
        """
        Fetch real-time price data for a given symbol.
        Args:
            symbol: Stock symbol (e.g., 'SBIN')
            exchange: Exchange name (e.g., 'NSE')
            segment: Segment (e.g., 'EQ' for equity)
        Returns:
            Dictionary with real-time price data (e.g., LTP, volume, etc.)
        """
        cur_time=Clock.now()
        st_time=cur_time-timedelta(minutes=1)
        data=self.get_candle_data(symbol,exchange,segment,st_time,cur_time,TimeInterval.MIN_1).tail(1)

        return data




    @handle_external_retryable_error   
    def get_realtime_price(self, symbol, exchange:Exchange, segment:Segment)->float:
        """
        Fetch real-time price data for a given symbol.
        Args:
            symbol: Stock symbol (e.g., 'SBIN')
            exchange: Exchange name (e.g., 'NSE')
            segment: Segment (e.g., 'EQ' for equity)
        Returns:
          
        """
        real_time_candle_data=self.get_realtime_candle_data(symbol=symbol,exchange=exchange,segment=segment)
        close_price=real_time_candle_data[OHLCV.CLOSE].iloc[0]
        return close_price

  
