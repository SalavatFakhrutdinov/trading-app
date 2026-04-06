"""Retest timing classification for detected levels."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from app.domain.enums import RetestType
from app.domain.market import LevelContext, MarketState


@dataclass(frozen=True, slots=True)
class RetestAnalysis:
    level: LevelContext
    days_since_touch: int | None
    is_near_retest: bool
    is_far_retest: bool


def classify_retest(
    history: Sequence[MarketState],
    level: LevelContext,
    *,
    near_retest_days: int = 7,
    tolerance_pct: float = 0.0025,
) -> RetestAnalysis:
    tolerance = level.level_price * tolerance_pct
    last_touch = None
    for candle in history:
        if candle.low - tolerance <= level.level_price <= candle.high + tolerance:
            last_touch = candle.timestamp

    if last_touch is None:
        updated = level.model_copy(update={"days_since_touch": None, "retest_type": RetestType.NONE})
        return RetestAnalysis(updated, None, False, False)

    days_since_touch = max((history[-1].timestamp - last_touch).days, 0)
    retest_type = RetestType.RETEST if days_since_touch <= near_retest_days else RetestType.FIRST_TOUCH
    updated = level.model_copy(update={"days_since_touch": days_since_touch, "retest_type": retest_type})
    return RetestAnalysis(
        updated,
        days_since_touch,
        days_since_touch <= near_retest_days,
        days_since_touch > near_retest_days,
    )
