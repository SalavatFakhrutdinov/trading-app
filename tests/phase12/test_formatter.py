from __future__ import annotations

from datetime import datetime, timezone

from app.domain.decision import AIDecision
from app.domain.enums import AIAction, PositionSide, SignalDirection
from app.domain.market import MarketState
from app.domain.signal import Signal
from app.domain.trade import Trade
from app.execution.execution_engine import ExecutionResult
from app.domain.order import Order
from app.domain.enums import OrderSide, OrderType
from app.monitoring.healthcheck import HealthCheckResult
from app.notifications.telegram.formatter import (
    format_ai_decision,
    format_health_summary,
    format_signal,
    format_trade_closed,
    format_trade_opened,
)


def _signal() -> Signal:
    return Signal(
        symbol="ETHUSDT",
        timestamp=datetime.now(timezone.utc),
        direction=SignalDirection.LONG,
        strength=0.8,
        entry_price=100,
        stop_loss=95,
        take_profit=115,
        metadata={"trend": "bullish"},
        setup_tags=["breakout"],
    )


def test_formatter_outputs_are_deterministic_and_readable() -> None:
    signal = _signal()
    ai = AIDecision(action=AIAction.APPROVE, confidence=0.9, reasoning="aligned")
    order = Order(symbol="ETHUSDT", side=OrderSide.BUY, type=OrderType.MARKET, quantity=1, timestamp=signal.timestamp)
    execution = ExecutionResult(True, "filled", 1, 100.1, "paper", order)
    market = MarketState(
        timestamp=signal.timestamp,
        symbol="ETHUSDT",
        timeframe="15m",
        open=100,
        high=101,
        low=99,
        close=100.5,
        volume=1000,
    )
    trade = Trade(
        symbol="ETHUSDT",
        entry_price=100,
        exit_price=105,
        quantity=1,
        side=PositionSide.LONG,
        pnl=5,
        pnl_percent=5,
        opened_at=signal.timestamp,
        closed_at=signal.timestamp,
        signal=signal,
        ai_decision=ai,
        market_snapshot=market,
    )
    no_rr = format_signal(signal)
    with_rr = format_signal(signal, rr=3.0)
    assert "Signal ETHUSDT" in no_rr
    assert "RR:" not in no_rr
    assert "RR: 3.00" in with_rr
    assert "AI Decision: approve".lower() in format_ai_decision(ai).lower()
    assert "Trade Opened: ETHUSDT" in format_trade_opened(execution)
    assert "Trade Closed: ETHUSDT" in format_trade_closed(trade)
    assert "Health: healthy" in format_health_summary(HealthCheckResult(status="healthy", checks={"config_loaded": True}))
