from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.domain.market import MarketState
from app.features.accumulation import analyze_accumulation


def test_accumulation_detects_compression_near_level() -> None:
    candles = [
        MarketState(
            timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc) + timedelta(minutes=index),
            symbol="BTCUSDT",
            timeframe="5m",
            open=100.0,
            high=100.4,
            low=99.8,
            close=100.1,
            volume=1000.0,
        )
        for index in range(10)
    ]
    analysis = analyze_accumulation(
        candles,
        level_price=100.0,
        lookback=10,
        tolerance_pct=0.005,
        narrow_range_threshold_pct=0.01,
        min_touches=3,
    )
    assert analysis.touches_count == 10
    assert analysis.is_narrow_range is True
    assert analysis.is_compressed_near_level is True
