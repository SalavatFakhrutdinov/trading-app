"""Feature computation layer exports."""

from .accumulation import AccumulationAnalysis, analyze_accumulation
from .atr import ATRThresholds, average_true_range, is_abnormal_bar, true_range
from .indicators import FeatureEngine, FeatureSnapshot
from .sma import price_vs_sma, simple_moving_average, sma_50, sma_200, sma_relationship
from .volatility import VolatilityAnalysis, analyze_volatility, classify_volatility_regime

__all__ = [
    "ATRThresholds",
    "AccumulationAnalysis",
    "FeatureEngine",
    "FeatureSnapshot",
    "VolatilityAnalysis",
    "analyze_accumulation",
    "analyze_volatility",
    "average_true_range",
    "classify_volatility_regime",
    "is_abnormal_bar",
    "price_vs_sma",
    "simple_moving_average",
    "sma_50",
    "sma_200",
    "sma_relationship",
    "true_range",
]
