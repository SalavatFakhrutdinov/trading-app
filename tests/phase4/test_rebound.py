from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.domain.enums import LevelType, SignalDirection
from app.domain.market import LevelContext, MarketState
from app.strategies.scenarios.impulse import ImpulseAnalysis
from app.strategies.scenarios.rebound import evaluate_rebound


def test_rebound_valid_and_invalid() -> None:
    candles = [
        MarketState(timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc) + timedelta(minutes=i), symbol="ETHUSDT", timeframe="15m", open=100, high=101, low=99.5, close=100.8, volume=1000)
        for i in range(5)
    ]
    level = LevelContext(level_price=100, timeframe="D1", level_type=LevelType.SUPPORT, strength_score=0.7)
    impulse = ImpulseAnalysis(False, None, 0.3, 0.8, 0)
    valid = evaluate_rebound(level=level, candles=candles, impulse=impulse, room_to_target_pct=3.0, far_retest_bias=True, abnormal_approach=False)
    invalid = evaluate_rebound(level=level, candles=candles, impulse=ImpulseAnalysis(True, SignalDirection.LONG, 0.8, 2.0, 2), room_to_target_pct=0.2, far_retest_bias=False, abnormal_approach=False)
    assert valid.valid is True
    assert valid.direction is SignalDirection.LONG
    assert invalid.valid is False
