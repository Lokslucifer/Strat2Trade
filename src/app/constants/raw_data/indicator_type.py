from enum import Enum

class IndicatorType(str,Enum):
    DONCHIAN="Donchian"
    DONCHIAN_UPPER="Donchian Upper"
    DONCHIAN_LOWER="Donchian Lower"
    EMA_50="EMA_50"
    EMA_20="EMA_20"
    EMA_10="EMA_10"
    RSI="RSI"
    MACD="MACD"
    MACD_SIGNAL_LINE="Signal Line"
    ATR="ATR"
    BOILLINGER="Boillinger"
    BOILLINGER_UPPER="Boillinger Upper"
    BOILLINGER_LOWER="Boillinger Lower"
    ADX="ADX"
    OBV="OBV"
    CMF="CMF"
    STOCHASTIC="Stochastic"
    STOCHASTIC_K="%k"
    STOCHASTIC_D="%D"

AVAILABLE_INDICATORS=[IndicatorType.DONCHIAN,
                      IndicatorType.EMA_10,
                      IndicatorType.EMA_20,
                      IndicatorType.EMA_50,
                      IndicatorType.RSI,
                      IndicatorType.MACD,
                      IndicatorType.ATR,
                      IndicatorType.BOILLINGER,
                      IndicatorType.ADX,
                      IndicatorType.OBV,
                      IndicatorType.CMF,
                      IndicatorType.STOCHASTIC]