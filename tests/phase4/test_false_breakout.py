from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.domain.enums import LevelType, SignalDirection
from app.domain.market import LevelContext, MarketState
from app.strategies.scenarios.false_breakout import evaluate_false_breakout
from app.strategies.scenarios.impulse import ImpulseAnalysis


def test_false_breakout_valid_and_invalid() -> None:
    candles = [
        MarketState(timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc) + timedelta(minutes=15*i), symbol="ETHUSDT", timeframe="15m", open=100, high=102 if i == 0 else 101, low=99, close=99.5 if i == 1 else 101, volume=1000)
        for i in range(2)
    ]
    level = LevelContext(level_price=100.5, timeframe="D1", level_type=LevelType.RESISTANCE, strength_score=0.7)
    valid = evaluate_false_breakout(level=level, candles=candles, impulse=ImpulseAnalysis(False, None, 0.2, 0.6, 0), window_min=15, window_max=60)
    invalid = evaluate_false_breakout(level=level, candles=candles, impulse=ImpulseAnalysis(True, SignalDirection.LONG, 0.8, 2.0, 2), window_min=15, window_max=60)
    assert valid.valid is True
    assert invalid.valid is False


def test_false_breakout_uses_timestamps_not_fixed_15m_assumption() -> None:
    candles = [
        MarketState(
            timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc) + timedelta(minutes=60 * i),
            symbol="ETHUSDT",
            timeframe="1h",
            open=100,
            high=102 if i == 0 else 101,
            low=99,
            close=99.5 if i == 1 else 101,
            volume=1000,
        )
        for i in range(2)
    ]
    level = LevelContext(level_price=100.5, timeframe="D1", level_type=LevelType.RESISTANCE, strength_score=0.7)
    result = evaluate_false_breakout(
        level=level,
        candles=candles,
        impulse=ImpulseAnalysis(False, None, 0.2, 0.6, 0),
        window_min=15,
        window_max=45,
    )
    assert result.valid is False
