from __future__ import annotations

import json
from datetime import datetime, timezone

from app.artifacts.run_context import RunContext
from app.artifacts.writers.signal_writer import SignalWriter
from app.artifacts.writers.snapshot_writer import SnapshotWriter
from app.domain.enums import PositionSide, SignalDirection
from app.domain.market import MarketState
from app.domain.order import Position
from app.domain.risk import Portfolio
from app.domain.signal import Signal


def test_signal_writer_outputs_expected_schema(tmp_path) -> None:
    context = RunContext(base_path=tmp_path, run_id="run-a")
    writer = SignalWriter(context.get_path("signals"))
    signal = Signal(
        symbol="BTCUSDT",
        timestamp=datetime(2025, 1, 1, tzinfo=timezone.utc),
        direction=SignalDirection.SHORT,
        strength=0.7,
        entry_price=100,
        stop_loss=105,
        take_profit=90,
        metadata={"tag": "fb"},
        setup_tags=["false_breakout"],
    )

    writer.write(signal)
    record = json.loads(context.get_path("signals").read_text(encoding="utf-8").strip())
    assert record["direction"] == "short"
    assert record["setup_tags"] == ["false_breakout"]


def test_snapshot_writer_serializes_market_portfolio_and_positions(tmp_path) -> None:
    context = RunContext(base_path=tmp_path, run_id="run-b")
    writer = SnapshotWriter(context.get_path("snapshots"))
    market = MarketState(
        timestamp=datetime(2025, 1, 1, tzinfo=timezone.utc),
        symbol="ETHUSDT",
        timeframe="15m",
        open=100,
        high=101,
        low=99,
        close=100.5,
        volume=1000,
    )
    position = Position(
        symbol="ETHUSDT",
        side=PositionSide.LONG,
        entry_price=100,
        quantity=1,
        stop_loss=95,
        take_profit=115,
        opened_at=datetime(2025, 1, 1, tzinfo=timezone.utc),
    )
    portfolio = Portfolio(balance=10_000, equity=10_000, open_positions=[position], max_drawdown=0)

    writer.write(market=market, portfolio=portfolio)
    record = json.loads(context.get_path("snapshots").read_text(encoding="utf-8").strip())
    assert record["market"]["symbol"] == "ETHUSDT"
    assert record["portfolio"]["equity"] == 10_000
    assert record["positions"][0]["side"] == "long"
    assert "decision" not in record["metadata"]
    assert "rehydrated_state" not in record
