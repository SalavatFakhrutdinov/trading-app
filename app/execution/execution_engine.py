"""Common execution engine contracts and helpers.

Execution v1 intentionally accepts canonical :class:`Order` objects directly.
The execution layer sits strictly after risk approval, so a separate
``ExecutionRequest`` wrapper would currently be dead weight. When orchestration
needs a richer handoff object in a later phase, that contract can be introduced
explicitly instead of kept as a half-used abstraction.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Protocol

from app.core.config import AppConfig
from app.domain.enums import OrderSide, OrderType, SignalDirection
from app.domain.market import MarketState
from app.domain.order import Order
from app.risk.risk_manager import RiskDecision


@dataclass(frozen=True, slots=True)
class ExecutionResult:
    accepted: bool
    status: str
    filled_quantity: float
    avg_fill_price: float | None
    execution_mode: str
    order: Order
    rejection_reason: str | None = None
    fee_paid: float = 0.0
    slippage_applied_bps: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class BaseExecutionEngine(Protocol):
    """Common execution contract for backtest, paper, and live adapters."""

    async def execute(
        self,
        order: Order,
        market: MarketState | None = None,
    ) -> ExecutionResult: ...


def build_order_from_risk_decision(
    risk_decision: RiskDecision,
    *,
    order_type: OrderType = OrderType.MARKET,
    timestamp: datetime | None = None,
) -> Order:
    """Translate an approved risk decision into the canonical execution order."""

    if not risk_decision.approved:
        raise ValueError("Cannot build order from unapproved risk decision")

    signal = risk_decision.signal
    if signal.direction is SignalDirection.FLAT:
        raise ValueError("Cannot build order from flat signal")
    side = OrderSide.BUY if signal.direction is SignalDirection.LONG else OrderSide.SELL
    price = risk_decision.adjusted_entry if order_type is not OrderType.MARKET else None
    return Order(
        symbol=signal.symbol,
        side=side,
        type=order_type,
        quantity=risk_decision.quantity or 0.0,
        price=price,
        stop_loss=risk_decision.adjusted_sl,
        take_profit=risk_decision.adjusted_tp,
        timestamp=timestamp or signal.timestamp,
    )


def get_execution_engine(
    config: AppConfig,
    *,
    broker_client: Any = None,
) -> BaseExecutionEngine:
    from app.execution.modes.backtest_engine import BacktestExecutionEngine
    from app.execution.modes.live_engine import LiveExecutionEngine
    from app.execution.modes.paper_engine import PaperExecutionEngine

    mode = config.execution.mode.lower()
    common_kwargs = {
        "default_slippage_bps": config.execution.default_slippage_bps,
        "default_fee_bps": config.execution.default_fee_bps,
        "allow_partial_fills": config.execution.allow_partial_fills,
    }
    if mode == "backtest":
        return BacktestExecutionEngine(**common_kwargs)
    if mode == "paper":
        return PaperExecutionEngine(**common_kwargs)
    if mode == "live":
        return LiveExecutionEngine(
            broker_client=broker_client,
            **common_kwargs,
        )
    raise ValueError(f"Unsupported execution mode: {config.execution.mode}")
