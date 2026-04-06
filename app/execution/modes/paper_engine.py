"""Paper trading execution mode.

Paper mode models a live-like shadow venue rather than historical replay.
It still stays deterministic in tests, but its semantics are intentionally
different from backtest mode:
- market orders use the current top-of-book when available
- limit orders wait on current snapshot crossing rather than replay assumptions
- metadata reflects venue-style simulated fills and latency placeholders
"""

from __future__ import annotations

from app.domain.enums import OrderSide, OrderType
from app.domain.market import MarketState
from app.domain.order import Order
from app.execution.execution_engine import ExecutionResult


class PaperExecutionEngine:
    """Realtime-style simulated venue with deterministic offline behavior."""

    def __init__(
        self,
        *,
        default_slippage_bps: float,
        default_fee_bps: float,
        allow_partial_fills: bool,
    ) -> None:
        self._slippage_bps = default_slippage_bps
        self._fee_bps = default_fee_bps
        self._allow_partial_fills = allow_partial_fills

    async def execute(self, order: Order, market: MarketState | None = None) -> ExecutionResult:
        if market is None:
            return ExecutionResult(
                accepted=False,
                status="rejected",
                filled_quantity=0.0,
                avg_fill_price=None,
                execution_mode="paper",
                order=order,
                rejection_reason="market_context_required",
                metadata={"simulation_style": "realtime_shadow"},
            )

        if order.type is OrderType.MARKET:
            reference = market.ask if order.side is OrderSide.BUY and market.ask is not None else (
                market.bid if order.side is OrderSide.SELL and market.bid is not None else market.close
            )
            fill = reference * (1 + self._slippage_bps / 10_000 if order.side is OrderSide.BUY else 1 - self._slippage_bps / 10_000)
            fee = fill * order.quantity * self._fee_bps / 10_000
            return ExecutionResult(
                accepted=True,
                status="filled",
                filled_quantity=order.quantity,
                avg_fill_price=fill,
                execution_mode="paper",
                order=order,
                fee_paid=fee,
                slippage_applied_bps=self._slippage_bps,
                metadata={
                    "latency_ms": 0,
                    "partial_fills_enabled": self._allow_partial_fills,
                    "simulation_style": "realtime_shadow",
                    "fill_assumption": "top_of_book_with_slippage",
                },
            )

        if order.price is not None and (
            (order.side is OrderSide.BUY and market.low <= order.price)
            or (order.side is OrderSide.SELL and market.high >= order.price)
        ):
            fee = order.price * order.quantity * self._fee_bps / 10_000
            return ExecutionResult(
                accepted=True,
                status="filled",
                filled_quantity=order.quantity,
                avg_fill_price=order.price,
                execution_mode="paper",
                order=order,
                fee_paid=fee,
                metadata={
                    "latency_ms": 0,
                    "partial_fills_enabled": self._allow_partial_fills,
                    "simulation_style": "realtime_shadow",
                    "fill_assumption": "snapshot_cross",
                },
            )

        return ExecutionResult(
            accepted=True,
            status="pending",
            filled_quantity=0.0,
            avg_fill_price=None,
            execution_mode="paper",
            order=order,
            metadata={
                "reason": "waiting_for_fill",
                "simulation_style": "realtime_shadow",
                "fill_assumption": "snapshot_cross",
            },
        )
