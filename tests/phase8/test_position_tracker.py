from __future__ import annotations

from datetime import datetime, timezone

from app.domain.enums import OrderSide, OrderType, PositionSide
from app.domain.market import MarketState
from app.domain.order import Order, Position
from app.execution.execution_engine import ExecutionResult
from app.execution.position_tracker import PositionTracker


def test_position_tracker_updates_long_short_and_marks_to_market() -> None:
    tracker = PositionTracker()
    open_order = Order(symbol="ETHUSDT", side=OrderSide.BUY, type=OrderType.MARKET, quantity=2, timestamp=datetime.now(timezone.utc))
    fill = ExecutionResult(True, "filled", 2, 100, "paper", open_order)
    opened = tracker.apply_execution(position=None, order=open_order, execution_result=fill)
    assert opened.position is not None and opened.position.side is PositionSide.LONG

    market = MarketState(
        timestamp=datetime.now(timezone.utc),
        symbol="ETHUSDT",
        timeframe="15m",
        open=105,
        high=106,
        low=104,
        close=105,
        volume=1000,
    )
    marked = tracker.mark_to_market(position=opened.position, market=market)
    assert marked.unrealized_pnl == 10

    close_order = Order(symbol="ETHUSDT", side=OrderSide.SELL, type=OrderType.MARKET, quantity=2, timestamp=datetime.now(timezone.utc))
    close_fill = ExecutionResult(True, "filled", 2, 105, "paper", close_order)
    closed = tracker.apply_execution(position=marked, order=close_order, execution_result=close_fill)
    assert closed.position is None
    assert closed.realized_pnl == 10


def test_position_tracker_explicitly_reports_reversal_not_supported_in_v1() -> None:
    tracker = PositionTracker()
    current = Position(
        symbol="ETHUSDT",
        side=PositionSide.SHORT,
        entry_price=100,
        quantity=1,
        stop_loss=103,
        take_profit=95,
        opened_at=datetime.now(timezone.utc),
    )
    reversing_order = Order(symbol="ETHUSDT", side=OrderSide.BUY, type=OrderType.MARKET, quantity=2, timestamp=datetime.now(timezone.utc))
    fill = ExecutionResult(True, "filled", 2, 98, "paper", reversing_order)
    update = tracker.apply_execution(position=current, order=reversing_order, execution_result=fill)
    assert update.status == "closed"
    assert update.position is None
    assert update.reversal_supported is False
    assert update.reversal_required is True
    assert update.residual_unapplied_quantity == 1
