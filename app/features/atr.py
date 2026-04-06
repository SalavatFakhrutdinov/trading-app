"""Average true range calculations."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from app.domain.market import MarketState


@dataclass(frozen=True, slots=True)
class ATRThresholds:
    x2: float
    x2_5: float
    x3: float


def true_range(
    current_high: float,
    current_low: float,
    previous_close: float | None,
) -> float:
    if previous_close is None:
        return current_high - current_low
    return max(
        current_high - current_low,
        abs(current_high - previous_close),
        abs(current_low - previous_close),
    )


def average_true_range(candles: Sequence[MarketState], period: int = 14) -> float | None:
    if period < 1:
        raise ValueError("period must be at least 1")
    if len(candles) < period:
        return None

    relevant = candles[-period:]
    ranges: list[float] = []
    previous_close: float | None = None
    if len(candles) > period:
        previous_close = candles[-period - 1].close
    for candle in relevant:
        ranges.append(true_range(candle.high, candle.low, previous_close))
        previous_close = candle.close
    return sum(ranges) / period


def build_atr_thresholds(atr_value: float | None) -> ATRThresholds | None:
    if atr_value is None:
        return None
    return ATRThresholds(x2=atr_value * 2.0, x2_5=atr_value * 2.5, x3=atr_value * 3.0)


def is_abnormal_bar(
    candle: MarketState,
    atr_value: float | None,
    threshold_multiple: float = 2.5,
) -> bool:
    if atr_value is None or atr_value <= 0:
        return False
    return (candle.high - candle.low) >= atr_value * threshold_multiple
