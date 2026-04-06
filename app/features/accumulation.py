"""Compression and accumulation analysis near a level."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from app.domain.market import MarketState


@dataclass(frozen=True, slots=True)
class AccumulationAnalysis:
    level_price: float
    lookback_used: int
    touches_count: int
    range_width_pct: float
    average_spread_to_level_pct: float
    is_narrow_range: bool
    is_compressed_near_level: bool


def analyze_accumulation(
    candles: Sequence[MarketState],
    *,
    level_price: float,
    lookback: int = 20,
    tolerance_pct: float = 0.0025,
    narrow_range_threshold_pct: float = 0.01,
    min_touches: int = 3,
) -> AccumulationAnalysis:
    if level_price <= 0:
        raise ValueError("level_price must be positive")
    if lookback < 1:
        raise ValueError("lookback must be at least 1")

    window = list(candles[-lookback:])
    if not window:
        return AccumulationAnalysis(level_price, 0, 0, 0.0, 0.0, False, False)

    tolerance = level_price * tolerance_pct
    touches = 0
    spreads: list[float] = []
    high = max(candle.high for candle in window)
    low = min(candle.low for candle in window)

    for candle in window:
        distance = min(
            abs(candle.high - level_price),
            abs(candle.low - level_price),
            abs(candle.close - level_price),
        )
        spreads.append(distance / level_price)
        if candle.low - tolerance <= level_price <= candle.high + tolerance:
            touches += 1

    range_width_pct = (high - low) / level_price
    avg_spread_pct = sum(spreads) / len(spreads)
    is_narrow_range = range_width_pct <= narrow_range_threshold_pct
    is_compressed = is_narrow_range and touches >= min_touches and avg_spread_pct <= tolerance_pct
    return AccumulationAnalysis(
        level_price=level_price,
        lookback_used=len(window),
        touches_count=touches,
        range_width_pct=range_width_pct,
        average_spread_to_level_pct=avg_spread_pct,
        is_narrow_range=is_narrow_range,
        is_compressed_near_level=is_compressed,
    )
