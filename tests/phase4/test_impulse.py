from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.domain.market import MarketState
from app.strategies.scenarios.impulse import analyze_impulse


def test_impulse_valid_and_invalid() -> None:
    valid = [
        MarketState(timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc) + timedelta(minutes=i), symbol="ETHUSDT", timeframe="15m", open=100+i, high=103+i, low=99+i, close=102.8+i, volume=1000)
        for i in range(20)
    ]
    invalid = [
        MarketState(timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc) + timedelta(minutes=i), symbol="ETHUSDT", timeframe="15m", open=100, high=101, low=99, close=100.1, volume=1000)
        for i in range(20)
    ]
    assert analyze_impulse(valid).is_valid is True
    assert analyze_impulse(invalid).is_valid is False
