from __future__ import annotations

from datetime import datetime, timezone

from app.domain.decision import AIDecision
from app.domain.enums import AIAction, OrderSide, OrderType, PositionSide, SignalDirection
from app.domain.order import Order, Position
from app.domain.risk import Portfolio
from app.domain.signal import Signal
from app.execution.execution_engine import ExecutionResult
from app.orchestrator.handlers import (
    ai_stop_reason,
    execution_stop_reason,
    get_position_for_symbol,
    risk_stop_reason,
    snapshot_positions,
    signal_stop_reason,
    validate_market_input,
)
from app.risk.risk_manager import RiskDecision


def _signal(direction: SignalDirection) -> Signal:
    return Signal(
        symbol="ETHUSDT",
        timestamp=datetime.now(timezone.utc),
        direction=direction,
        strength=0.8,
        entry_price=100,
        stop_loss=95 if direction is SignalDirection.LONG else 105 if direction is SignalDirection.SHORT else 100,
        take_profit=115 if direction is SignalDirection.LONG else 90 if direction is SignalDirection.SHORT else 100,
        metadata={},
        setup_tags=[],
    )


def test_handlers_return_stop_reasons_without_business_logic() -> None:
    flat_signal = _signal(SignalDirection.FLAT)
    ai = AIDecision(action=AIAction.REJECT, confidence=0.2, reasoning="no", reject_reason="reject")
    risk = RiskDecision(approved=False, rejection_reason="risk", signal=_signal(SignalDirection.LONG), ai_decision=AIDecision(action=AIAction.APPROVE, confidence=0.9, reasoning="ok"))
    order = Order(symbol="ETHUSDT", side=OrderSide.BUY, type=OrderType.MARKET, quantity=1, timestamp=datetime.now(timezone.utc))
    execution = ExecutionResult(False, "rejected", 0, None, "paper", order, rejection_reason="exec")

    assert validate_market_input(None) == "missing_market_input"
    assert signal_stop_reason(flat_signal) == "flat_signal"
    assert ai_stop_reason(ai) == "reject"
    assert risk_stop_reason(risk) == "risk"
    assert execution_stop_reason(execution) == "exec"


def test_get_position_for_symbol_returns_matching_position() -> None:
    position = Position(
        symbol="ETHUSDT",
        side=PositionSide.LONG,
        entry_price=100,
        quantity=1,
        stop_loss=95,
        take_profit=115,
        opened_at=datetime.now(timezone.utc),
    )
    portfolio = Portfolio(balance=1000, equity=1000, open_positions=[position], max_drawdown=0)
    assert get_position_for_symbol(portfolio, "ETHUSDT") == position
    assert get_position_for_symbol(portfolio, "BTCUSDT") is None


def test_snapshot_positions_is_flow_control_only() -> None:
    position = Position(
        symbol="ETHUSDT",
        side=PositionSide.LONG,
        entry_price=100,
        quantity=1,
        stop_loss=95,
        take_profit=115,
        opened_at=datetime.now(timezone.utc),
    )
    replacement = position.model_copy(update={"quantity": 2})
    other = position.model_copy(update={"symbol": "BTCUSDT"})
    portfolio = Portfolio(balance=1000, equity=1000, open_positions=[position, other], max_drawdown=0)
    result = snapshot_positions(portfolio, updated_position=replacement, symbol="ETHUSDT")
    assert result == [other, replacement]
    assert portfolio.open_positions[0].quantity == 1
