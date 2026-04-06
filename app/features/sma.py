"""Simple moving average utilities."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Literal


def simple_moving_average(values: Sequence[float], period: int) -> float | None:
    if period < 1:
        raise ValueError("period must be at least 1")
    if len(values) < period:
        return None
    window = values[-period:]
    return sum(window) / period


def sma_50(values: Sequence[float]) -> float | None:
    return simple_moving_average(values, 50)


def sma_200(values: Sequence[float]) -> float | None:
    return simple_moving_average(values, 200)


def price_vs_sma(price: float, sma_value: float | None) -> float | None:
    if sma_value is None or sma_value == 0:
        return None
    return (price - sma_value) / sma_value


def sma_relationship(
    fast_sma: float | None,
    slow_sma: float | None,
) -> Literal["bullish", "bearish", "flat", "undefined"]:
    if fast_sma is None or slow_sma is None:
        return "undefined"
    if fast_sma > slow_sma:
        return "bullish"
    if fast_sma < slow_sma:
        return "bearish"
    return "flat"
