from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.domain.enums import SignalDirection
from app.domain.market import MarketState
from app.strategies.entry.ltf_confirmation import confirm_ltf


def _series(timeframe: str, sign: int) -> list[MarketState]:
    return [
        MarketState(timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc) + timedelta(minutes=i), symbol="ETHUSDT", timeframe=timeframe, open=100+i*sign, high=102+i*sign, low=99+i*sign, close=101+i*sign, volume=1000)
        for i in range(10)
    ]


def test_ltf_confirmation_aligned_and_not_aligned() -> None:
    aligned = confirm_ltf({"D1": _series("D1", 1), "H4": _series("H4", 1), "H1": _series("H1", 1), "15m": _series("15m", 1)}, direction=SignalDirection.LONG)
    not_aligned = confirm_ltf({"D1": _series("D1", 1), "H4": _series("H4", 1), "H1": _series("H1", -1), "15m": _series("15m", -1)}, direction=SignalDirection.LONG)
    assert aligned.confirmed is True
    assert not_aligned.confirmed is False
