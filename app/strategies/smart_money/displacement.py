"""Displacement candle detection."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from app.domain.enums import SignalDirection
from app.domain.market import MarketState
from app.features.atr import average_true_range


@dataclass(frozen=True, slots=True)
class DisplacementAnalysis:
    detected: bool
    direction: SignalDirection | None
    atr_multiple: float | None
    body_ratio: float
    closing_efficiency: float


def detect_displacement(candles: Sequence[MarketState], *, atr_period: int = 14) -> DisplacementAnalysis:
    if not candles:
        return DisplacementAnalysis(False, None, None, 0.0, 0.0)
    latest = candles[-1]
    atr = average_true_range(candles, period=min(atr_period, len(candles)))
    candle_range = latest.high - latest.low
    atr_multiple = (candle_range / atr) if atr not in (None, 0) else None
    body = abs(latest.close - latest.open)
    body_ratio = (body / candle_range) if candle_range > 0 else 0.0
    direction = SignalDirection.LONG if latest.close > latest.open else SignalDirection.SHORT if latest.close < latest.open else None
    if direction is SignalDirection.LONG:
        closing_efficiency = ((latest.close - latest.low) / candle_range) if candle_range > 0 else 0.0
    elif direction is SignalDirection.SHORT:
        closing_efficiency = ((latest.high - latest.close) / candle_range) if candle_range > 0 else 0.0
    else:
        closing_efficiency = 0.0
    detected = (
        direction is not None
        and atr_multiple is not None
        and atr_multiple >= 1.0
        and body_ratio >= 0.5
        and closing_efficiency >= 0.65
    )
    return DisplacementAnalysis(detected, direction, atr_multiple, body_ratio, closing_efficiency)
