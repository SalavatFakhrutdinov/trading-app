"""Live execution abstraction with mockable broker boundary."""

from __future__ import annotations

from typing import Any, Protocol

from app.domain.market import MarketState
from app.domain.order import Order
from app.execution.execution_engine import ExecutionResult


class BrokerClient(Protocol):
    async def submit_order(self, order: Order) -> dict[str, Any] | ExecutionResult: ...


class LiveExecutionEngine:
    def __init__(
        self,
        *,
        broker_client: BrokerClient | None,
        default_slippage_bps: float,
        default_fee_bps: float,
        allow_partial_fills: bool,
    ) -> None:
        self._broker_client = broker_client
        self._slippage_bps = default_slippage_bps
        self._fee_bps = default_fee_bps
        self._allow_partial_fills = allow_partial_fills

    async def execute(self, order: Order, market: MarketState | None = None) -> ExecutionResult:
        del market
        if self._broker_client is None:
            return ExecutionResult(
                accepted=False,
                status="rejected",
                filled_quantity=0.0,
                avg_fill_price=None,
                execution_mode="live",
                order=order,
                rejection_reason="broker_client_not_configured",
            )

        response = await self._broker_client.submit_order(order)
        if isinstance(response, ExecutionResult):
            return response
        return ExecutionResult(
            accepted=bool(response.get("accepted", False)),
            status=str(response.get("status", "rejected")),
            filled_quantity=float(response.get("filled_quantity", 0.0)),
            avg_fill_price=(
                float(response["avg_fill_price"])
                if response.get("avg_fill_price") is not None
                else None
            ),
            execution_mode="live",
            order=order,
            rejection_reason=response.get("rejection_reason"),
            fee_paid=float(response.get("fee_paid", 0.0)),
            slippage_applied_bps=float(response.get("slippage_applied_bps", self._slippage_bps)),
            metadata={
                "partial_fills_enabled": self._allow_partial_fills,
                **dict(response.get("metadata", {})),
            },
        )
