from __future__ import annotations

from datetime import datetime, timezone

from app.domain.enums import OrderSide, OrderType
from app.domain.market import MarketState
from app.domain.order import Order
from app.execution.modes.backtest_engine import BacktestExecutionEngine


def _market() -> MarketState:
    return MarketState(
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


async def test_backtest_engine_market_and_limit_behavior() -> None:
    engine = BacktestExecutionEngine(default_slippage_bps=5, default_fee_bps=5, allow_partial_fills=True)
    market_order = Order(symbol="ETHUSDT", side=OrderSide.BUY, type=OrderType.MARKET, quantity=1, timestamp=datetime.now(timezone.utc))
    limit_fill = Order(symbol="ETHUSDT", side=OrderSide.BUY, type=OrderType.LIMIT, quantity=1, price=98, timestamp=datetime.now(timezone.utc))
    limit_wait = Order(symbol="ETHUSDT", side=OrderSide.BUY, type=OrderType.LIMIT, quantity=1, price=96, timestamp=datetime.now(timezone.utc))
    market_fill = await engine.execute(market_order, _market())
    filled = await engine.execute(limit_fill, _market())
    waiting = await engine.execute(limit_wait, _market())
    assert market_fill.status == "filled"
    assert market_fill.avg_fill_price is not None and market_fill.avg_fill_price > 101
    assert market_fill.metadata["simulation_style"] == "historical_replay"
    assert market_fill.metadata["fill_assumption"] == "snapshot_with_slippage"
    assert filled.status == "filled"
    assert filled.metadata["fill_assumption"] == "candle_touch"
    assert waiting.status == "pending"
    assert waiting.metadata["reason"] == "limit_not_reached"
