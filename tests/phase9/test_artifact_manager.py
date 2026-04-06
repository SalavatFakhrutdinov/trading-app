from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from app.artifacts.artifact_manager import ArtifactManager
from app.artifacts.run_context import RunContext
from app.core.config import load_app_config
from app.domain.decision import AIDecision
from app.domain.enums import AIAction, OrderSide, OrderType, PositionSide, SignalDirection
from app.domain.market import MarketState
from app.domain.order import Order, Position
from app.domain.risk import Portfolio
from app.domain.signal import Signal
from app.execution.execution_engine import ExecutionResult
from app.risk.risk_manager import RiskManager
from app.execution.trade_manager import TradeManager


def _signal() -> Signal:
    return Signal(
        symbol="ETHUSDT",
        timestamp=datetime(2025, 1, 1, tzinfo=timezone.utc),
        direction=SignalDirection.LONG,
        strength=0.8,
        entry_price=100,
        stop_loss=95,
        take_profit=115,
        metadata={"source": "strategy"},
        setup_tags=["breakout"],
    )


def _market(price: float = 100.0) -> MarketState:
    return MarketState(
        timestamp=datetime(2025, 1, 1, tzinfo=timezone.utc),
        symbol="ETHUSDT",
        timeframe="15m",
        open=price,
        high=price + 1,
        low=price - 1,
        close=price,
        volume=1000,
        bid=price - 0.1,
        ask=price + 0.1,
    )


def test_artifact_manager_creates_run_folder_and_appends_jsonl(tmp_path) -> None:
    config = load_app_config("configs/config.yaml")
    context = RunContext(base_path=tmp_path, run_id="phase9-run")
    manager = ArtifactManager(context, config=config)
    signal = _signal()
    ai = AIDecision(action=AIAction.APPROVE, confidence=0.9, reasoning="ok")
    risk = RiskManager(config).assess(
        signal=signal,
        ai_decision=ai,
        portfolio=Portfolio(balance=10_000, equity=10_000, open_positions=[], max_drawdown=0),
        market=_market(),
    )
    order = Order(
        symbol="ETHUSDT",
        side=OrderSide.BUY,
        type=OrderType.MARKET,
        quantity=risk.quantity or 1,
        stop_loss=risk.adjusted_sl,
        take_profit=risk.adjusted_tp,
        timestamp=signal.timestamp,
    )
    execution = ExecutionResult(
        accepted=True,
        status="filled",
        filled_quantity=order.quantity,
        avg_fill_price=100.1,
        execution_mode="paper",
        order=order,
    )

    manager.log_signal(signal)
    manager.log_ai_decision(ai)
    manager.log_risk(risk)
    manager.log_execution(execution)
    manager.log_signal(signal)

    assert context.get_path("config").exists()
    lines = context.get_path("signals").read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 2
    record = json.loads(lines[0])
    assert record["symbol"] == "ETHUSDT"


def test_artifact_manager_is_a_thin_delegator_to_writers(tmp_path) -> None:
    context = RunContext(base_path=tmp_path, run_id="delegator-run")
    manager = ArtifactManager(context)
    signal = _signal()
    calls: list[tuple[str, object]] = []

    class _SpyWriter:
        def __init__(self, label: str) -> None:
            self.label = label

        def write(self, payload) -> None:
            calls.append((self.label, payload))

    manager._signal_writer = _SpyWriter("signal")  # type: ignore[attr-defined]
    manager._ai_writer = _SpyWriter("ai")  # type: ignore[attr-defined]

    ai = AIDecision(action=AIAction.APPROVE, confidence=0.9, reasoning="ok")
    original_tags = list(signal.setup_tags)
    manager.log_signal(signal)
    manager.log_ai_decision(ai)

    assert calls == [("signal", signal), ("ai", ai)]
    assert signal.setup_tags == original_tags
    assert context.run_path == Path(tmp_path) / "delegator-run"


def test_artifact_manager_integration_flow_writes_trade_only_on_full_close(tmp_path) -> None:
    config = load_app_config("configs/config.yaml")
    context = RunContext(base_path=tmp_path, run_id="flow-run")
    manager = ArtifactManager(context, config=config)
    signal = _signal()
    ai = AIDecision(action=AIAction.APPROVE, confidence=0.95, reasoning="aligned")
    portfolio = Portfolio(balance=10_000, equity=10_000, open_positions=[], max_drawdown=0)
    market = _market(100)
    risk = RiskManager(config).assess(signal=signal, ai_decision=ai, portfolio=portfolio, market=market)
    order = Order(
        symbol="ETHUSDT",
        side=OrderSide.BUY,
        type=OrderType.MARKET,
        quantity=risk.quantity or 1,
        stop_loss=risk.adjusted_sl,
        take_profit=risk.adjusted_tp,
        timestamp=signal.timestamp,
    )
    open_result = ExecutionResult(True, "filled", order.quantity, 100.0, "paper", order)
    opened_position = Position(
        symbol="ETHUSDT",
        side=PositionSide.LONG,
        entry_price=100,
        quantity=order.quantity,
        stop_loss=95,
        take_profit=115,
        opened_at=signal.timestamp,
    )
    close_order = Order(
        symbol="ETHUSDT",
        side=OrderSide.SELL,
        type=OrderType.MARKET,
        quantity=order.quantity,
        timestamp=signal.timestamp,
    )
    close_result = ExecutionResult(True, "filled", order.quantity, 105.0, "paper", close_order)
    lifecycle = TradeManager().process_execution(
        order=close_order,
        execution_result=close_result,
        signal=signal,
        ai_decision=ai,
        market=_market(105),
        position=opened_position,
    )

    manager.log_signal(signal)
    manager.log_ai_decision(ai)
    manager.log_risk(risk)
    manager.log_execution(open_result)
    manager.log_snapshot(market=market, portfolio=portfolio, positions=portfolio.open_positions)
    if lifecycle.trade is not None:
        manager.log_trade(lifecycle.trade)

    trade_lines = context.get_path("trades").read_text(encoding="utf-8").strip().splitlines()
    assert len(trade_lines) == 1
    trade_record = json.loads(trade_lines[0])
    assert trade_record["exit_price"] == 105.0
    assert trade_record["ai_decision"]["action"] == "approve"
