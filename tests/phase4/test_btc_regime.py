from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.domain.enums import Trend
from app.domain.market import MarketState
from app.strategies.context.btc_regime import analyze_btc_regime


def _history(direction: str) -> list[MarketState]:
    candles = []
    for index in range(220):
        base = 100 + index if direction == "up" else 400 - index if direction == "down" else 200 + (index % 3)
        candles.append(
            MarketState(
                timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc) + timedelta(days=index),
                symbol="BTCUSDT",
                timeframe="D1",
                open=base - 1,
                high=base + 2,
                low=base - 2,
                close=base,
                volume=1000.0,
            )
        )
    return candles


def test_btc_regime_bullish_case() -> None:
    assert analyze_btc_regime(_history("up")).bias is Trend.BULLISH


def test_btc_regime_bearish_case() -> None:
    assert analyze_btc_regime(_history("down")).bias is Trend.BEARISH


def test_btc_regime_neutral_case() -> None:
    assert analyze_btc_regime(_history("flat")).bias is Trend.SIDEWAYS
