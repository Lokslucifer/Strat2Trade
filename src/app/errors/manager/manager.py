

from data_fetcher.market import MarketDataFetcher
from broker.interface import  BrokerInterface
from errors.errors import *
from core.time.custom_date_time.interface import CustomDateTime
from utils.logger import logger
import logging
import time
from typing import Union


class ErrorManager:
    """
    Centralized error handler for retryable and non-retryable external errors.
    Responsible for handling broker/data_fetcher retries, authentication failures,
    rate limits, and server-side transient issues.
    """

    def __init__(self):


        # Retry config
        self.auth_retry_interval = 30
        self.rate_limit_retry_interval = 60
        self.server_error_retry_interval = 60

        self.auth_max_retries = 1
        self.rate_limit_max_retries = 3
        self.server_error_max_retries = 4

    # -------------------------------------------------------
    # Retryable Error Handling
    # -------------------------------------------------------
    def handle_retryable_error(self, error:Exception, source:Union[MarketDataFetcher,BrokerInterface],func, *args, **kwargs):
        """
        Handles errors that can be retried (authentication, rate limits, server errors).
        Decides appropriate retry logic based on error type.
        """
       
        func_name = getattr(func, "__name__", str(func))

        if isinstance(error, AuthenticationError):
            logger.warning(f"[AUTH ERROR] Retrying authentication for {error.source}. Function: {func_name}")
            return self._handle_authentication_error(error,source, func, *args, **kwargs)

        elif isinstance(error, RateLimitingError):
            logger.warning(f"[RATE LIMIT] Retrying {func_name} up to {self.rate_limit_max_retries} times...")
            return self._retry_with_backoff(func, self.rate_limit_max_retries, self.rate_limit_retry_interval, *args, **kwargs)

        elif isinstance(error, ExternalServerError):
            logger.warning(f"[SERVER ERROR] Retrying {func_name} up to {self.server_error_max_retries} times...")
            return self._retry_with_backoff(func, self.server_error_max_retries, self.server_error_retry_interval, *args, **kwargs)

        else:
            raise error
  


    # -------------------------------------------------------
    # Authentication Error Handling
    # -------------------------------------------------------
    def _handle_authentication_error(self, error: AuthenticationError,source:Union[MarketDataFetcher,BrokerInterface], func, *args, **kwargs):
        """
        Handles authentication failures by re-authenticating and retrying once.
        """
        func_name = getattr(func, "__name__", str(func))
  
        logger.info(f"Re-authenticating {error.source}...")
        source.authenticate()

        time.sleep(self.auth_retry_interval)
        logger.info(f"Retrying {func_name} after authentication...")
        return func(*args, **kwargs)


     

    # -------------------------------------------------------
    # Generic Retry Logic
    # -------------------------------------------------------
    def _retry_with_backoff(self, func, max_retries, sleep_interval, *args, **kwargs):
        """
        Retry logic for transient errors with a fixed backoff interval.
        """
        func_name = getattr(func, "__name__", str(func))
        for attempt in range(1, max_retries + 1):
            try:
                logger.info(f"[RETRY] Attempt {attempt}/{max_retries} for {func_name}")
                return func(*args, **kwargs)

            except Exception as e:
                if(isinstance(e,ExternalRetryAbleMixin)):
                    if attempt == max_retries:
                        logger.error(f"[RETRY FAILED] Exhausted retries for {func_name}")
                    else:
                        logger.warning(f"[RETRY] {func_name} failed with {type(e).__name__}, retrying in {sleep_interval}s...")
                        time.sleep(sleep_interval)
                        continue
                raise


    # -------------------------------------------------------
    # Non-Retryable Error Handling
    # -------------------------------------------------------
    def handle_non_retryable_error(self, error: Exception):
        """
        Logs and escalates non-retryable errors.
        """

        if isinstance(error, NonCrashError):
            logger.error(f"[NON-CRASH ERROR] {error}")

        else:
            logger.critical(f"[CRITICAL FAILURE] {error}")
            raise error





        
           


