import os
import webbrowser
from datetime import datetime
import pandas as pd
from fyers_apiv3 import fyersModel
from utils.auth_listener import run_auth_listener
from core.time.time_zone import TZ

from constants.config import EnvKeys

from constants.external import ExternalSource
from errors.errors import *
from errors.mapper.broker.fyers import map_status_to_error
from errors.handler import handle_external_retryable_error

from constants.market import Exchange,Segment
from data_fetcher.market.ohlcv.fyers.mapper import FyersEnumMapper

from constants.market import TimeInterval
from constants.raw_data import OHLCV
from utils.logger import logger

# Assuming OHLCDataFetcher is a parent class with abstract methods
class FyerOHLCVFetcherBase:
    def __init__(self):
        print("reinitialised")
     
        self.mapper=FyersEnumMapper
        self.authenticate()
        self.provider_name="Fyers"
        self.source=f"{ExternalSource.DATA_PROVIDER}-{self.provider_name}"
        super().__init__()

    
    def get_provider_name(self):
        return self.provider_name
    

    def authenticate(self):
        # Fetch environment variables
        try:
            redirect_url = os.environ[EnvKeys.FYERS_REDIRECT_URL]
            port_num = os.environ[EnvKeys.FYERS_REDIRECT_PORT]
            client_id = os.environ[EnvKeys.FYERS_CLIENTID]
            secret_key = os.environ[EnvKeys.FYERS_SECRETKEY]
        except KeyError as e:
            raise ConfigurationError("Fyers OHLC Data Fetcher","Environment variable missing", f"{e.args[0]} not found") from e

        # Convert port number to int
        try:
            port_num = int(port_num)
        except ValueError as e:
            raise ConfigurationError("Fyers OHLC Data Fetcher",f"Invalid environment setup: {EnvKeys.FYERS_REDIRECT_PORT}", f"Value '{port_num}' is not an integer") from e

        redirect_uri = f"http://{redirect_url}:{port_num}/"
        grant_type = "authorization_code"
        response_type = "code"
        state = "sample"

        # Initialize session and open login URL
        try:
            appSession = fyersModel.SessionModel(
                client_id=client_id,
                redirect_uri=redirect_uri,
                response_type=response_type,
                state=state,
                secret_key=secret_key,
                grant_type=grant_type
            )
            generateTokenUrl = appSession.generate_authcode()
            webbrowser.open(generateTokenUrl, new=1)
        except Exception as e:
            raise ExternalCrashError(source=self.source,base_message="Fyers Session Initialization",
                                    message=f"Failed to initialize Fyers session or open login URL: {str(e)}") from e

        # Capture auth code from listener
        try:
            auth_code = run_auth_listener(redirect_url, port_num, "auth_code")
            if not auth_code:
                raise InternalCrashError("AuthListener", "Failed to obtain auth code from listener")
        except Exception as e:
            raise InternalCrashError("AuthListener", f"Listener error: {str(e)}") from e

        # Generate access token and initialize FyersModel
        try:
            appSession.set_token(auth_code)
            response = appSession.generate_token()
            if "access_token" not in response:
                raise ExternalCrashError(source=self.source,base_message="AuthGenerator",
                                    message=f"Failed to generate access token: {response.get('message', 'Unknown error')}")
            
            self.access_token = response["access_token"]

            self.fyers = fyersModel.FyersModel(
                token=self.access_token,
                is_async=False,
                client_id=client_id,
                log_path=os.environ.get(EnvKeys.FYERS_DATA_FETCHER_LOG_PATH, "")
            )
        except Exception as e:
            raise ExternalCrashError(source=self.source,base_message="Fyers Token Generation",
                                    message=f"Failed during access token generation or FyersModel initialization: {str(e)}") from e

    def _map_interval(self, interval: TimeInterval) -> str:
        """
        Map interval to Fyers API resolution parameter.
        Args:
            interval: Time interval ('1d', '1h', '5m', etc.)
        Returns:
            Fyers API resolution (e.g., 'D', '60', '5')
        """
        interval_map = {
            TimeInterval.MIN_1: "1",
            TimeInterval.MIN_5: "5",
            TimeInterval.MIN_15: "15",
            TimeInterval.MIN_30: "30",
            TimeInterval.HOUR_1: "60",
            TimeInterval.HOUR_4: "240",
            TimeInterval.DAY_1: "D"
        }
        if interval not in interval_map:
            raise InternalInvalidInputError("Map Internal in Fyers OHLC Data Fetcher",f"Unsupported interval: {interval}. Supported: {list(interval_map.keys())}")
        return interval_map[interval]
    
    def _extract_candle_data_from_response(self,response:dict):
                # Extract candles and create DataFrame
        try:
            candles = response["candles"]
            if not candles:
                return pd.DataFrame(columns=[OHLCV.TIME, OHLCV.OPEN, OHLCV.HIGH, OHLCV.LOW, OHLCV.CLOSE, OHLCV.VOLUME])
            
            # Create DataFrame with correct column order
            stock_data = pd.DataFrame(
                candles,
                columns=[OHLCV.TIME, OHLCV.OPEN, OHLCV.HIGH, OHLCV.LOW, OHLCV.CLOSE, OHLCV.VOLUME]
            )
            logger.debug(TZ)
            # Convert epoch time to datetime
            stock_data[OHLCV.TIME] = pd.to_datetime(stock_data[OHLCV.TIME], unit="s",utc=True).dt.tz_convert(TZ)
            return stock_data
        except Exception as e:
            raise ExternalResponseSchemaInvalidError(self.source,"candle data Response",f"Response Parsing Error:{e}")


    @handle_external_retryable_error
    def get_candle_data(self, symbol: str, exchange: Exchange, segment: Segment, start: datetime, end: datetime, interval: TimeInterval=TimeInterval.DAY_1) -> pd.DataFrame:
        """
        Fetch historical OHLC data for a given symbol.

        Args:
            symbol: Stock symbol (e.g., 'SBIN')
            exchange: Exchange name (e.g., 'NSE')
            segment: Segment (e.g., 'EQ' for equity)
            start: Start date (datetime object)
            end: End date (datetime object)
            interval: Time interval (e.g., '1d', '1h', '5m')
        Returns:
            Pandas DataFrame with columns: time, open, high, low, close, volume

        Note:For Other than 1D, all other range should be with in 100 days from current real time to access
        """
        print("logger called")
        exchange=self.mapper._exchange_mapping(exchange=exchange)
        segment=self.mapper._segment_mapping(segment=segment)
        # Construct Fyers symbol
        fyers_symbol = f"{exchange}:{symbol}-{segment}"

        logger.debug(fyers_symbol)
        

        # Map interval to Fyers resolution
        resolution = self._map_interval(interval)
        
        # Prepare query for historical data
        query = {
            "symbol": fyers_symbol,
            "resolution": resolution,
            "date_format": "0",  # Use epoch time for consistency
            "range_from": str(int(start.timestamp())),  # Convert datetime to epoch
            "range_to": str(int(end.timestamp())),      # Convert datetime to epoch
            "cont_flag": "1" if segment == "FUT" else "0"  # Continuous data for futures
        }
        
        # Fetch historical data
        response = self.fyers.history(query)
        code = response.get("code", 0)
        success= response.get("s","error")

        
        # Check for API errors
        if success=="ok":
            return self._extract_candle_data_from_response(response=response)
 
        error_message = response.get("message", "Unknown error from broker API")
        map_status_to_error(status_code=code,base_message="Error in Getting candle data",message=error_message)

    

    
    def _extract_quota_data_from_response(self,response):
        try:
           # Extract quote data
            quote_data = response["d"][0]
            symbol=quote_data["n"]
            data_values=quote_data["v"]
            
            # Return relevant fields
            return {
                "Symbol": symbol,
                # "Ltp": data_values["lp"],  # Last Traded Price
                OHLCV.OPEN: data_values["open_price"],
                OHLCV.HIGH: data_values["high_price"],
                OHLCV.LOW: data_values["low_price"],
                OHLCV.CLOSE: data_values["lp"],
                OHLCV.VOLUME: data_values["volume"],
                OHLCV.TIME: datetime.fromtimestamp(int(data_values["tt"]),tz=TZ)  # Timestamp
            }
        except Exception as e:
            raise ExternalResponseSchemaInvalidError(self.source,"Quota data Response",f"Response Parsing Error:{e}")

  
