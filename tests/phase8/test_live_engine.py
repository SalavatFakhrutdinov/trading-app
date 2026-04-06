from __future__ import annotations

from datetime import datetime, timezone

from app.domain.enums import OrderSide, OrderType
from app.domain.order import Order
from app.execution.modes.live_engine import LiveExecutionEngine


class FakeBrokerClient:
    async def submit_order(self, order: Order) -> dict[str, object]:
        return {
            "accepted": True,
            "status": "filled",
            "filled_quantity": order.quantity,
            "avg_fill_price": 100.25,
            "metadata": {"broker": "fake"},
        }


async def test_live_engine_uses_mock_broker_and_rejection_path() -> None:
    order = Order(symbol="ETHUSDT", side=OrderSide.BUY, type=OrderType.MARKET, quantity=1, timestamp=datetime.now(timezone.utc))
    ok_engine = LiveExecutionEngine(
        broker_client=FakeBrokerClient(),
        default_slippage_bps=5,
        default_fee_bps=5,
        allow_partial_fills=True,
    )
    rejected_engine = LiveExecutionEngine(
        broker_client=None,
        default_slippage_bps=5,
        default_fee_bps=5,
        allow_partial_fills=True,
    )
    filled = await ok_engine.execute(order)
    rejected = await rejected_engine.execute(order)
    assert filled.status == "filled"
    assert rejected.accepted is False
