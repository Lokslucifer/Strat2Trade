
from data_fetcher.market.ohlcv.interface import OHLCVDataFetcherInterface
from data_fetcher.market.ohlcv.fyers.base import FyerOHLCVFetcherBase

from errors.mapper.broker.fyers import map_status_to_error
from errors.handler import handle_external_retryable_error

from constants.market import Exchange,Segment
from constants.raw_data import OHLCV
from constants.market import Segment,Exchange
from utils.logger import logger

# Assuming OHLCDataFetcher is a parent class with abstract methods
class FyersOHLCVFetcherReal(FyerOHLCVFetcherBase,OHLCVDataFetcherInterface):
    def __init__(self):
        print("initialised")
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

        exchange=self.mapper._exchange_mapping(exchange=exchange)
        segment=self.mapper._segment_mapping(segment=segment)
        
        # Construct Fyers symbol
        fyers_symbol = f"{exchange}:{symbol}-{segment}"
        
        # Prepare query for quotes endpoint
        query = {
            "symbols": fyers_symbol
        }
        
        # Fetch real-time data
        response = self.fyers.quotes(query)
        code = response.get("code", 0)
        success= response.get("s","error")
        logger.debug(response)
        if success=="ok":
            return self._extract_quota_data_from_response(response=response)
        
        error_message = response.get("message", "Unknown error from broker API")
        map_status_to_error(status_code=code,base_message="Error in Getting real time data",message=error_message)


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
        return real_time_candle_data[OHLCV.CLOSE]

  
