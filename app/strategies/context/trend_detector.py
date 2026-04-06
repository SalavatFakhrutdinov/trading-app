"""Deterministic multi-timeframe trend detection."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from app.domain.enums import Trend
from app.domain.market import MarketState
from app.features.sma import simple_moving_average, sma_relationship


@dataclass(frozen=True, slots=True)
class TimeframeTrend:
    timeframe: str
    trend: Trend
    sma_fast: float | None
    sma_slow: float | None
    structure_bias: Trend


@dataclass(frozen=True, slots=True)
class TrendAnalysis:
    by_timeframe: dict[str, TimeframeTrend]
    global_trend: Trend
    local_trend: Trend
    aligned: bool
    global_local_aligned: bool


def detect_trends(histories: Mapping[str, Sequence[MarketState]]) -> TrendAnalysis:
    by_timeframe: dict[str, TimeframeTrend] = {}
    for timeframe in ("D1", "H4", "H1", "15m"):
        candles = list(histories.get(timeframe, ()))
        by_timeframe[timeframe] = _detect_timeframe_trend(timeframe, candles)

    global_trend = _combine(by_timeframe["D1"].trend, by_timeframe["H4"].trend)
    local_trend = _combine(by_timeframe["H1"].trend, by_timeframe["15m"].trend)
    aligned = global_trend == local_trend and global_trend is not Trend.SIDEWAYS
    return TrendAnalysis(
        by_timeframe=by_timeframe,
        global_trend=global_trend,
        local_trend=local_trend,
        aligned=aligned,
        global_local_aligned=aligned,
    )


def _detect_timeframe_trend(timeframe: str, candles: Sequence[MarketState]) -> TimeframeTrend:
    if len(candles) < 3:
        return TimeframeTrend(timeframe, Trend.SIDEWAYS, None, None, Trend.SIDEWAYS)

    closes = [candle.close for candle in candles]
    fast_period = min(10, len(closes))
    slow_period = min(20, len(closes))
    sma_fast = simple_moving_average(closes, fast_period)
    sma_slow = simple_moving_average(closes, slow_period)
    relationship = sma_relationship(sma_fast, sma_slow)

    recent = candles[-3:]
    higher_highs = recent[-1].high > recent[-2].high > recent[-3].high
    higher_lows = recent[-1].low > recent[-2].low > recent[-3].low
    lower_highs = recent[-1].high < recent[-2].high < recent[-3].high
    lower_lows = recent[-1].low < recent[-2].low < recent[-3].low

    if higher_highs and higher_lows:
        structure = Trend.BULLISH
    elif lower_highs and lower_lows:
        structure = Trend.BEARISH
    else:
        structure = Trend.SIDEWAYS

    if relationship == "bullish" or structure is Trend.BULLISH:
        trend = Trend.BULLISH
    elif relationship == "bearish" or structure is Trend.BEARISH:
        trend = Trend.BEARISH
    else:
        trend = Trend.SIDEWAYS

    return TimeframeTrend(timeframe, trend, sma_fast, sma_slow, structure)


def _combine(first: Trend, second: Trend) -> Trend:
    if first == second:
        return first
    return Trend.SIDEWAYS
