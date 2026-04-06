"""Fair value gap detection."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from app.domain.enums import SignalDirection
from app.domain.market import MarketState


@dataclass(frozen=True, slots=True)
class FVG:
    direction: SignalDirection
    lower_bound: float
    upper_bound: float
    index: int
    size: float
    midpoint: float


def detect_fair_value_gaps(candles: Sequence[MarketState]) -> list[FVG]:
    gaps: list[FVG] = []
    for index in range(2, len(candles)):
        first = candles[index - 2]
        third = candles[index]
        if third.low > first.high:
            size = third.low - first.high
            gaps.append(FVG(SignalDirection.LONG, first.high, third.low, index, size, first.high + size / 2))
        elif third.high < first.low:
            size = first.low - third.high
            gaps.append(FVG(SignalDirection.SHORT, third.high, first.low, index, size, third.high + size / 2))
    return gaps
