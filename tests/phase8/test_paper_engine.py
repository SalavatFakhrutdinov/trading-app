from __future__ import annotations

from datetime import datetime, timezone

from app.domain.enums import OrderSide, OrderType
from app.domain.market import MarketState
from app.domain.order import Order
from app.execution.modes.paper_engine import PaperExecutionEngine


async def test_paper_engine_simulates_fill_and_pending() -> None:
    engine = PaperExecutionEngine(default_slippage_bps=5, default_fee_bps=5, allow_partial_fills=True)
    market = MarketState(
        timestamp=datetime.now(timezone.utc),
        symbol="ETHUSDT",
        timeframe="15m",
        open=100,
        high=103,
        low=97,
        close=101,
        volume=1000,
        bid=100.8,
        ask=101.2,
    )
    market_order = Order(symbol="ETHUSDT", side=OrderSide.SELL, type=OrderType.MARKET, quantity=1, timestamp=datetime.now(timezone.utc))
    limit_wait = Order(symbol="ETHUSDT", side=OrderSide.SELL, type=OrderType.LIMIT, quantity=1, price=104, timestamp=datetime.now(timezone.utc))
    filled = await engine.execute(market_order, market)
    pending = await engine.execute(limit_wait, market)
    assert filled.status == "filled"
    assert filled.avg_fill_price is not None and filled.avg_fill_price < 101
    assert filled.metadata["simulation_style"] == "realtime_shadow"
    assert filled.metadata["fill_assumption"] == "top_of_book_with_slippage"
    assert pending.status == "pending"
    assert pending.metadata["reason"] == "waiting_for_fill"
