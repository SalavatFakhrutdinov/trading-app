from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.domain.enums import Trend
from app.domain.market import MarketState
from app.strategies.context.trend_detector import detect_trends


def _series(timeframe: str, sign: int) -> list[MarketState]:
    candles = []
    for index in range(25):
        base = 100 + sign * index
        candles.append(
            MarketState(
                timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc) + timedelta(minutes=index),
                symbol="ETHUSDT",
                timeframe=timeframe,
                open=base,
                high=base + 2,
                low=base - 2,
                close=base + sign,
                volume=1000.0,
            )
        )
    return candles


def test_trend_detector_bullish_bearish_sideways_and_alignment() -> None:
    bullish = detect_trends({"D1": _series("D1", 1), "H4": _series("H4", 1), "H1": _series("H1", 1), "15m": _series("15m", 1)})
    bearish = detect_trends({"D1": _series("D1", -1), "H4": _series("H4", -1), "H1": _series("H1", -1), "15m": _series("15m", -1)})
    sideways = detect_trends({"D1": _series("D1", 0), "H4": _series("H4", 0), "H1": _series("H1", 0), "15m": _series("15m", 0)})
    assert bullish.global_trend is Trend.BULLISH and bullish.aligned is True
    assert bearish.local_trend is Trend.BEARISH
    assert sideways.global_trend is Trend.SIDEWAYS
