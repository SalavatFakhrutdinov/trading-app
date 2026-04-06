from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.domain.enums import VolatilityRegime
from app.domain.market import MarketState
from app.features.volatility import analyze_volatility, classify_volatility_regime


def _series(step: float) -> list[MarketState]:
    candles: list[MarketState] = []
    for index in range(30):
        center = 100.0 + index * 0.2
        width = step if index < 20 else step / 2
        candles.append(
            MarketState(
                timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc) + timedelta(minutes=index),
                symbol="BTCUSDT",
                timeframe="1m",
                open=center - width / 4,
                high=center + width / 2,
                low=center - width / 2,
                close=center,
                volume=1000.0,
            )
        )
    return candles


def test_volatility_detects_contraction() -> None:
    analysis = analyze_volatility(_series(8.0), atr_period=14, lookback=10, contraction_ratio=0.9)
    assert analysis.normalized_atr is not None
    assert analysis.is_contraction is True


def test_classify_volatility_regime() -> None:
    assert classify_volatility_regime(0.01, 0.01) is VolatilityRegime.NORMAL
    assert classify_volatility_regime(0.02, 0.01) is VolatilityRegime.HIGH
