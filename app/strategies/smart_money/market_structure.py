"""Simple market structure analysis."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from app.domain.enums import Trend
from app.domain.market import MarketState


@dataclass(frozen=True, slots=True)
class MarketStructureAnalysis:
    trend: Trend
    higher_highs: bool
    higher_lows: bool
    lower_highs: bool
    lower_lows: bool
    structure_shift: bool
    structure_break: str | None


def analyze_market_structure(candles: Sequence[MarketState]) -> MarketStructureAnalysis:
    if len(candles) < 4:
        return MarketStructureAnalysis(Trend.SIDEWAYS, False, False, False, False, False, None)
    highs = [c.high for c in candles[-4:]]
    lows = [c.low for c in candles[-4:]]
    higher_highs = highs[0] < highs[1] < highs[2] < highs[3]
    higher_lows = lows[0] < lows[1] < lows[2] < lows[3]
    lower_highs = highs[0] > highs[1] > highs[2] > highs[3]
    lower_lows = lows[0] > lows[1] > lows[2] > lows[3]
    if higher_highs and higher_lows:
        trend = Trend.BULLISH
    elif lower_highs and lower_lows:
        trend = Trend.BEARISH
    else:
        trend = Trend.SIDEWAYS
    structure_shift = (higher_highs and not higher_lows) or (lower_lows and not lower_highs)
    structure_break = None
    if higher_highs and not higher_lows:
        structure_break = "break_of_high"
    elif lower_lows and not lower_highs:
        structure_break = "break_of_low"
    return MarketStructureAnalysis(
        trend,
        higher_highs,
        higher_lows,
        lower_highs,
        lower_lows,
        structure_shift,
        structure_break,
    )
