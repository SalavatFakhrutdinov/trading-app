from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.domain.enums import LevelType, RetestType
from app.domain.market import LevelContext, MarketState
from app.strategies.context.retest_classifier import classify_retest


def test_retest_classifier_near_far_none_cases() -> None:
    now = datetime(2024, 1, 20, tzinfo=timezone.utc)
    history = [
        MarketState(
            timestamp=now - timedelta(days=day),
            symbol="ETHUSDT",
            timeframe="D1",
            open=100,
            high=102,
            low=98 if day in {2, 10} else 99.5,
            close=100,
            volume=1000.0,
        )
        for day in range(12, -1, -1)
    ]
    level = LevelContext(level_price=99, timeframe="D1", level_type=LevelType.SUPPORT, strength_score=0.8)
    near = classify_retest(history, level, near_retest_days=7)
    far = classify_retest(history[:-5], level, near_retest_days=2)
    none = classify_retest(history, level.model_copy(update={"level_price": 80.0}), near_retest_days=7)
    assert near.level.retest_type is RetestType.RETEST
    assert far.level.retest_type is RetestType.FIRST_TOUCH
    assert none.level.retest_type is RetestType.NONE
