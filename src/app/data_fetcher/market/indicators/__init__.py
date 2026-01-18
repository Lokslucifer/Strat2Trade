import pandas as pd
import numpy as np
from typing import List
from constants.raw_data import OHLCV, IndicatorType


class IndicatorCalculator:
    @staticmethod
    def compute_indicators(stock_data: pd.DataFrame, indicator_types: List[IndicatorType]) -> pd.DataFrame:
        """
        Compute technical indicators for OHLCV data.
        """
        stock = stock_data.copy()

        # --- Donchian Channel ---
        if IndicatorType.DONCHIAN in indicator_types:
            stock[IndicatorType.DONCHIAN_UPPER] = stock[OHLCV.HIGH].rolling(20, min_periods=20).max()
            stock[IndicatorType.DONCHIAN_LOWER] = stock[OHLCV.LOW].rolling(20, min_periods=20).min()

        # --- EMA (10, 20, 50) ---
        ema_periods = [
            (10, IndicatorType.EMA_10),
            (20, IndicatorType.EMA_20),
            (50, IndicatorType.EMA_50),
        ]
        for period, name in ema_periods:
            if name in indicator_types:
                stock[name] = stock[OHLCV.CLOSE].ewm(span=period, adjust=False).mean()

        # --- RSI ---
        if IndicatorType.RSI in indicator_types:
            delta = stock[OHLCV.CLOSE].diff()
            gain = delta.where(delta > 0, 0.0)
            loss = -delta.where(delta < 0, 0.0)
            avg_gain = gain.ewm(com=13, adjust=False).mean()
            avg_loss = loss.ewm(com=13, adjust=False).mean()
            rs = avg_gain / avg_loss.replace(0, np.nan)
            stock[IndicatorType.RSI] = 100 - (100 / (1 + rs))

        # --- MACD ---
        if IndicatorType.MACD in indicator_types:
            ema12 = stock[OHLCV.CLOSE].ewm(span=12, adjust=False).mean()
            ema26 = stock[OHLCV.CLOSE].ewm(span=26, adjust=False).mean()
            macd = ema12 - ema26
            stock[IndicatorType.MACD] = macd
            stock[IndicatorType.MACD_SIGNAL_LINE] = macd.ewm(span=9, adjust=False).mean()

        # --- ATR ---
        if IndicatorType.ATR in indicator_types:
            high_low = stock[OHLCV.HIGH] - stock[OHLCV.LOW]
            high_close = (stock[OHLCV.HIGH] - stock[OHLCV.CLOSE].shift()).abs()
            low_close = (stock[OHLCV.LOW] - stock[OHLCV.CLOSE].shift()).abs()
            true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
            stock[IndicatorType.ATR] = true_range.rolling(14, min_periods=14).mean()

        # --- Bollinger Bands (20 SMA) ---
        if IndicatorType.BOILLINGER in indicator_types:
            sma20 = stock[OHLCV.CLOSE].rolling(20, min_periods=20).mean()
            std20 = stock[OHLCV.CLOSE].rolling(20, min_periods=20).std()
            stock[IndicatorType.BOILLINGER_UPPER] = sma20 + (2 * std20)
            stock[IndicatorType.BOILLINGER_LOWER] = sma20 - (2 * std20)

        # --- ADX ---
        if IndicatorType.ADX in indicator_types:
            high = stock[OHLCV.HIGH]
            low = stock[OHLCV.LOW]
            close = stock[OHLCV.CLOSE]

            # Directional movement
            high_diff = high.diff()
            low_diff = low.shift() - low

            plus_dm = np.where((high_diff > low_diff) & (high_diff > 0), high_diff, 0.0)
            minus_dm = np.where((low_diff > high_diff) & (low_diff > 0), low_diff, 0.0)

            # True Range
            tr = pd.concat([
                high - low,
                (high - close.shift()).abs(),
                (low - close.shift()).abs()
            ], axis=1).max(axis=1)

            # ATR
            atr = tr.rolling(14, min_periods=14).mean()

            # DI
            plus_di = 100 * pd.Series(plus_dm, index=stock.index).rolling(14, min_periods=14).mean() / atr
            minus_di = 100 * pd.Series(minus_dm, index=stock.index).rolling(14, min_periods=14).mean() / atr

            # DX
            dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di)

            # ADX
            stock[IndicatorType.ADX] = dx.rolling(14, min_periods=14).mean()



        # --- OBV ---
        if IndicatorType.OBV in indicator_types:
            direction = np.sign(stock[OHLCV.CLOSE].diff().fillna(0))
            stock[IndicatorType.OBV] = (direction * stock[OHLCV.VOLUME]).cumsum()

        # --- CMF ---
        if IndicatorType.CMF in indicator_types:
            hl_range = (stock[OHLCV.HIGH] - stock[OHLCV.LOW]).replace(0, np.nan)
            mf_mult = ((stock[OHLCV.CLOSE] - stock[OHLCV.LOW]) -
                       (stock[OHLCV.HIGH] - stock[OHLCV.CLOSE])) / hl_range
            mf_vol = mf_mult * stock[OHLCV.VOLUME]
            stock[IndicatorType.CMF] = (
                mf_vol.rolling(20, min_periods=20).sum() /
                stock[OHLCV.VOLUME].rolling(20, min_periods=20).sum()
            )

        # --- Stochastic Oscillator ---
        if IndicatorType.STOCHASTIC in indicator_types:
            low14 = stock[OHLCV.LOW].rolling(14, min_periods=14).min()
            high14 = stock[OHLCV.HIGH].rolling(14, min_periods=14).max()
            denom = (high14 - low14).replace(0, np.nan)
            stock[IndicatorType.STOCHASTIC_K] = 100 * (stock[OHLCV.CLOSE] - low14) / denom
            stock[IndicatorType.STOCHASTIC_D] = stock[IndicatorType.STOCHASTIC_K].rolling(3, min_periods=3).mean()
        
  
        return stock.dropna()
