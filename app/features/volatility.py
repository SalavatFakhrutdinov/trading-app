"""Volatility analysis utilities."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from app.domain.enums import VolatilityRegime
from app.domain.market import MarketState
from app.features.atr import average_true_range


@dataclass(frozen=True, slots=True)
class VolatilityAnalysis:
    atr: float | None
    normalized_atr: float | None
    realized_range_pct: float | None
    baseline_normalized_atr: float | None
    is_contraction: bool
    is_expansion: bool
    regime: VolatilityRegime | None


def analyze_volatility(
    candles: Sequence[MarketState],
    *,
    atr_period: int = 14,
    lookback: int = 20,
    contraction_ratio: float = 0.8,
    expansion_ratio: float = 1.2,
) -> VolatilityAnalysis:
    if not candles:
        return VolatilityAnalysis(None, None, None, None, False, False, None)

    atr_value = average_true_range(candles, period=atr_period)
    latest_close = candles[-1].close
    normalized_atr = atr_value / latest_close if atr_value is not None and latest_close else None

    window = list(candles[-lookback:])
    window_high = max(candle.high for candle in window)
    window_low = min(candle.low for candle in window)
    realized_range_pct = ((window_high - window_low) / latest_close) if latest_close else None

    baseline_values: list[float] = []
    for end in range(atr_period, len(candles)):
        subseries = candles[:end]
        baseline_atr = average_true_range(subseries, period=atr_period)
        if baseline_atr is None:
            continue
        baseline_values.append(baseline_atr / subseries[-1].close)

    baseline_window = baseline_values[-lookback:] if baseline_values else []
    baseline_normalized_atr = (
        sum(baseline_window) / len(baseline_window) if baseline_window else normalized_atr
    )

    is_contraction = (
        normalized_atr is not None
        and baseline_normalized_atr is not None
        and normalized_atr <= baseline_normalized_atr * contraction_ratio
    )
    is_expansion = (
        normalized_atr is not None
        and baseline_normalized_atr is not None
        and normalized_atr >= baseline_normalized_atr * expansion_ratio
    )
    regime = classify_volatility_regime(normalized_atr, baseline_normalized_atr)

    return VolatilityAnalysis(
        atr=atr_value,
        normalized_atr=normalized_atr,
        realized_range_pct=realized_range_pct,
        baseline_normalized_atr=baseline_normalized_atr,
        is_contraction=is_contraction,
        is_expansion=is_expansion,
        regime=regime,
    )


def classify_volatility_regime(
    normalized_atr: float | None,
    baseline_normalized_atr: float | None,
) -> VolatilityRegime | None:
    if normalized_atr is None or baseline_normalized_atr is None or baseline_normalized_atr <= 0:
        return None
    ratio = normalized_atr / baseline_normalized_atr
    if ratio < 0.75:
        return VolatilityRegime.LOW
    if ratio > 2.25:
        return VolatilityRegime.EXTREME
    if ratio > 1.25:
        return VolatilityRegime.HIGH
    return VolatilityRegime.NORMAL
