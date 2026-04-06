from __future__ import annotations

from datetime import datetime, timezone

from app.domain.decision import AIDecision
from app.domain.enums import AIAction, OrderSide, OrderType, PositionSide, SignalDirection
from app.domain.market import MarketState
from app.domain.order import Order, Position
from app.domain.signal import Signal
from app.execution.execution_engine import ExecutionResult
from app.execution.trade_manager import TradeManager


def _signal() -> Signal:
    return Signal(
        symbol="ETHUSDT",
        timestamp=datetime.now(timezone.utc),
        direction=SignalDirection.LONG,
        strength=0.8,
        entry_price=100,
        stop_loss=95,
        take_profit=115,
        metadata={},
        setup_tags=[],
    )


def _market(price: float) -> MarketState:
    return MarketState(
        timestamp=datetime.now(timezone.utc),
        symbol="ETHUSDT",
        timeframe="15m",
        open=price,
        high=price + 1,
        low=price - 1,
        close=price,
        volume=1000,
    )


def test_trade_manager_opens_and_closes_trade_lifecycle() -> None:
    manager = TradeManager()
    signal = _signal()
    ai = AIDecision(action=AIAction.APPROVE, confidence=0.9, reasoning="ok")
    open_order = Order(symbol="ETHUSDT", side=OrderSide.BUY, type=OrderType.MARKET, quantity=1, timestamp=datetime.now(timezone.utc))
    open_fill = ExecutionResult(True, "filled", 1, 100, "paper", open_order)
    opened = manager.process_execution(
        order=open_order,
        execution_result=open_fill,
        signal=signal,
        ai_decision=ai,
        market=_market(100),
        position=None,
    )
    assert opened.position is not None
    assert opened.position_updated is True
    assert opened.trade_artifact_created is False

    close_order = Order(symbol="ETHUSDT", side=OrderSide.SELL, type=OrderType.MARKET, quantity=1, timestamp=datetime.now(timezone.utc))
    close_fill = ExecutionResult(True, "filled", 1, 105, "paper", close_order)
    closed = manager.process_execution(
        order=close_order,
        execution_result=close_fill,
        signal=signal,
        ai_decision=ai,
        market=_market(105),
        position=opened.position,
    )
    assert closed.position is None
    assert closed.trade is not None
    assert closed.trade.side is PositionSide.LONG
    assert closed.trade_closed is True
    assert closed.trade_artifact_created is True


def test_trade_manager_partial_close_updates_position_without_trade_artifact() -> None:
    manager = TradeManager()
    signal = _signal()
    ai = AIDecision(action=AIAction.APPROVE, confidence=0.9, reasoning="ok")
    existing = Position(
        symbol="ETHUSDT",
        side=PositionSide.LONG,
        entry_price=100,
        quantity=2,
        stop_loss=95,
        take_profit=115,
        opened_at=datetime.now(timezone.utc),
    )
    partial_close_order = Order(symbol="ETHUSDT", side=OrderSide.SELL, type=OrderType.MARKET, quantity=1, timestamp=datetime.now(timezone.utc))
    partial_fill = ExecutionResult(True, "filled", 1, 105, "paper", partial_close_order)
    result = manager.process_execution(
        order=partial_close_order,
        execution_result=partial_fill,
        signal=signal,
        ai_decision=ai,
        market=_market(105),
        position=existing,
    )
    assert result.status == "reduced"
    assert result.position is not None and result.position.quantity == 1
    assert result.trade is None
    assert result.position_updated is True
    assert result.trade_artifact_created is False
