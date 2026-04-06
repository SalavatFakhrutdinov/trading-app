"""Liquidity sweep detection."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from app.domain.market import MarketState


@dataclass(frozen=True, slots=True)
class LiquiditySweepAnalysis:
    swept_high: bool
    swept_low: bool
    classification: str | None
    reclaimed_level: bool
    sweep_magnitude_pct: float
    tags: list[str]


def detect_liquidity_sweep(candles: Sequence[MarketState]) -> LiquiditySweepAnalysis:
    if len(candles) < 2:
        return LiquiditySweepAnalysis(False, False, None, False, 0.0, [])
    latest = candles[-1]
    prev = candles[-2]
    swept_high = latest.high > prev.high and latest.close < prev.high
    swept_low = latest.low < prev.low and latest.close > prev.low
    tags = []
    classification = None
    reclaimed_level = False
    magnitude_pct = 0.0
    if swept_high:
        tags.append("liquidity_sweep_high")
        classification = "buy_side_sweep"
        reclaimed_level = latest.close < prev.high
        magnitude_pct = (latest.high - prev.high) / prev.high
    if swept_low:
        tags.append("liquidity_sweep_low")
        classification = "sell_side_sweep"
        reclaimed_level = latest.close > prev.low
        magnitude_pct = (prev.low - latest.low) / prev.low
    return LiquiditySweepAnalysis(
        swept_high,
        swept_low,
        classification,
        reclaimed_level,
        magnitude_pct,
        tags,
    )
