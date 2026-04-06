from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.domain.market import MarketState
from app.features.atr import average_true_range, build_atr_thresholds, is_abnormal_bar, true_range


def _candle(index: int, *, high: float, low: float, close: float) -> MarketState:
    return MarketState(
        timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc) + timedelta(minutes=index),
        symbol="BTCUSDT",
        timeframe="1m",
        open=(high + low) / 2,
        high=high,
        low=low,
        close=close,
        volume=1000.0,
    )


def test_true_range_uses_previous_close() -> None:
    assert true_range(110.0, 100.0, 95.0) == 15.0


def test_average_true_range_and_abnormal_bar() -> None:
    candles = [_candle(index, high=100 + index + 2, low=100 + index - 2, close=100 + index) for index in range(20)]
    atr_value = average_true_range(candles, period=14)
    assert atr_value is not None
    thresholds = build_atr_thresholds(atr_value)
    assert thresholds is not None
    abnormal = _candle(21, high=140.0, low=100.0, close=130.0)
    assert is_abnormal_bar(abnormal, atr_value, threshold_multiple=2.5) is True
    assert thresholds.x3 > thresholds.x2_5 > thresholds.x2
