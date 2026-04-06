from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.features.orderflow.tape_reader import analyze_tape


def test_tape_reader_detects_burst_and_large_trades() -> None:
    now = datetime.now(timezone.utc)
    trades = [
        {"side": "buy", "size": 1000.0, "price": 100.0, "notional": 100_000.0, "timestamp": now - timedelta(seconds=20)},
        {"side": "buy", "size": 800.0, "price": 100.0, "notional": 80_000.0, "timestamp": now - timedelta(seconds=10)},
        {"side": "sell", "size": 500.0, "price": 100.0, "notional": 50_000.0, "timestamp": now},
    ]
    metrics = analyze_tape(
        trades,
        large_trade_threshold_notional=75_000.0,
        burst_trade_count=3,
        burst_volume_threshold=200_000.0,
    )
    assert metrics.large_trade_count == 2
    assert metrics.burst_detected is True
    assert metrics.aggressive_buy_ratio > metrics.aggressive_sell_ratio
