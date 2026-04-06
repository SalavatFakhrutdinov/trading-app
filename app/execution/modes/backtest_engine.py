"""Backtest execution mode.

This is a v1 historical replay simulator, not a research-grade market
microstructure model. Fills are determined from the supplied candle/snapshot
context with intentionally simple assumptions:
- market orders fill immediately from the replay snapshot with configured slippage
- limit orders fill when the candle touches the limit price
- no queue priority or intra-bar sequencing is modeled
- no realistic partial fills or depth-consumption model is applied yet
"""

from __future__ import annotations

from app.domain.enums import OrderSide, OrderType
from app.domain.market import MarketState
from app.domain.order import Order
from app.execution.execution_engine import ExecutionResult


class BacktestExecutionEngine:
    """Historical replay executor using candle-style fill assumptions."""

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
                execution_mode="backtest",
                order=order,
                rejection_reason="market_context_required",
                metadata={"simulation_style": "historical_replay"},
            )

        if order.type is OrderType.MARKET:
            fill_price = _market_fill_price(order, market, self._slippage_bps)
            fee = (fill_price * order.quantity) * self._fee_bps / 10_000
            return ExecutionResult(
                accepted=True,
                status="filled",
                filled_quantity=order.quantity,
                avg_fill_price=fill_price,
                execution_mode="backtest",
                order=order,
                fee_paid=fee,
                slippage_applied_bps=self._slippage_bps,
                metadata={
                    "partial_fills_enabled": self._allow_partial_fills,
                    "simulation_style": "historical_replay",
                    "fill_assumption": "snapshot_with_slippage",
                },
            )

        if _limit_fills(order, market):
            fill_price = order.price
            fee = (fill_price or 0.0) * order.quantity * self._fee_bps / 10_000
            return ExecutionResult(
                accepted=True,
                status="filled",
                filled_quantity=order.quantity,
                avg_fill_price=fill_price,
                execution_mode="backtest",
                order=order,
                fee_paid=fee,
                metadata={
                    "partial_fills_enabled": self._allow_partial_fills,
                    "simulation_style": "historical_replay",
                    "fill_assumption": "candle_touch",
                },
            )

        return ExecutionResult(
            accepted=True,
            status="pending",
            filled_quantity=0.0,
            avg_fill_price=None,
            execution_mode="backtest",
            order=order,
            metadata={
                "reason": "limit_not_reached",
                "simulation_style": "historical_replay",
                "fill_assumption": "candle_touch",
            },
        )


def _market_fill_price(order: Order, market: MarketState, slippage_bps: float) -> float:
    reference = market.ask if order.side is OrderSide.BUY and market.ask is not None else (
        market.bid if order.side is OrderSide.SELL and market.bid is not None else market.close
    )
    slippage_multiplier = 1 + slippage_bps / 10_000 if order.side is OrderSide.BUY else 1 - slippage_bps / 10_000
    return reference * slippage_multiplier


def _limit_fills(order: Order, market: MarketState) -> bool:
    if order.price is None:
        return False
    if order.side is OrderSide.BUY:
        return market.low <= order.price
    return market.high >= order.price
