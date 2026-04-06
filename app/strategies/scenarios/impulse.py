"""Reusable impulse validation."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from app.domain.enums import SignalDirection
from app.domain.market import MarketState
from app.features.atr import average_true_range


@dataclass(frozen=True, slots=True)
class ImpulseAnalysis:
    is_valid: bool
    direction: SignalDirection | None
    body_ratio: float
    atr_multiple: float | None
    follow_through_bars: int


def analyze_impulse(
    candles: Sequence[MarketState],
    *,
    atr_period: int = 14,
    min_body_ratio: float = 0.5,
    min_atr_multiple: float = 0.9,
) -> ImpulseAnalysis:
    if not candles:
        return ImpulseAnalysis(False, None, 0.0, None, 0)
    latest = candles[-1]
    candle_range = latest.high - latest.low
    body = abs(latest.close - latest.open)
    body_ratio = (body / candle_range) if candle_range > 0 else 0.0
    atr = average_true_range(candles, period=min(atr_period, len(candles)))
    atr_multiple = (candle_range / atr) if atr not in (None, 0) else None
    direction = None
    if latest.close > latest.open:
        direction = SignalDirection.LONG
    elif latest.close < latest.open:
        direction = SignalDirection.SHORT

    follow_through = 0
    reference_close = latest.close
    for candle in candles[-3:]:
        if direction is SignalDirection.LONG and candle.close >= reference_close:
            follow_through += 1
        elif direction is SignalDirection.SHORT and candle.close <= reference_close:
            follow_through += 1

    is_valid = (
        direction is not None
        and body_ratio >= min_body_ratio
        and (atr_multiple is None or atr_multiple >= min_atr_multiple)
        and follow_through >= 1
    )
    return ImpulseAnalysis(is_valid, direction, body_ratio, atr_multiple, follow_through)
