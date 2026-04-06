from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.domain.enums import LevelType, SignalDirection
from app.domain.market import LevelContext, MarketState
from app.strategies.scenarios.breakout import evaluate_breakout
from app.strategies.scenarios.impulse import analyze_impulse


def test_breakout_valid_and_invalid() -> None:
    candles = [
        MarketState(timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc) + timedelta(minutes=i), symbol="ETHUSDT", timeframe="15m", open=99+i*0.2, high=100+i*0.2, low=98.5+i*0.2, close=99.8+i*0.2, volume=1000)
        for i in range(15)
    ]
    impulse = analyze_impulse(candles)
    level = LevelContext(level_price=100.5, timeframe="D1", level_type=LevelType.RESISTANCE, strength_score=0.8)
    valid = evaluate_breakout(level=level, candles=candles, impulse=impulse, room_to_target_pct=2.0)
    invalid = evaluate_breakout(level=level, candles=candles, impulse=impulse.model_copy(update={"is_valid": False}) if hasattr(impulse, "model_copy") else impulse.__class__(False, impulse.direction, impulse.body_ratio, impulse.atr_multiple, impulse.follow_through_bars), room_to_target_pct=0.1)
    assert valid.direction is SignalDirection.LONG
    assert valid.valid is True
    assert invalid.valid is False
