"""Lower-timeframe confirmation checks."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from app.domain.enums import SignalDirection, Trend
from app.domain.market import MarketState
from app.strategies.context.trend_detector import detect_trends
from app.strategies.smart_money.market_structure import analyze_market_structure


@dataclass(frozen=True, slots=True)
class LTFConfirmation:
    confirmed: bool
    tags: list[str]
    local_trend: Trend


def confirm_ltf(
    histories: Mapping[str, Sequence[MarketState]],
    *,
    direction: SignalDirection,
) -> LTFConfirmation:
    trend_analysis = detect_trends(histories)
    structure = analyze_market_structure(histories.get("15m", ()))
    tags: list[str] = []
    local_ok = (
        direction is SignalDirection.LONG and trend_analysis.local_trend is Trend.BULLISH
    ) or (
        direction is SignalDirection.SHORT and trend_analysis.local_trend is Trend.BEARISH
    )
    if local_ok:
        tags.append("ltf_trend_aligned")
    structure_ok = (
        direction is SignalDirection.LONG and structure.trend is Trend.BULLISH
    ) or (
        direction is SignalDirection.SHORT and structure.trend is Trend.BEARISH
    )
    if structure_ok:
        tags.append("ltf_structure_confirmed")
    return LTFConfirmation(local_ok and structure_ok, tags, trend_analysis.local_trend)
