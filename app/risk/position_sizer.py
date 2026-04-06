"""Position sizing under canonical project risk constraints."""

from __future__ import annotations

from dataclasses import dataclass

from .capital_allocator import CapitalAllocation
from .leverage_guard import LeverageCheck, validate_leverage


@dataclass(frozen=True, slots=True)
class PositionSizeResult:
    valid: bool
    quantity: float
    stop_distance: float
    notional_used: float
    max_loss_at_stop: float
    leverage_check: LeverageCheck
    rejection_reason: str | None = None


def size_position(
    *,
    equity: float,
    entry_price: float,
    stop_loss: float,
    position_notional_cap: float,
    max_loss_per_trade: float,
    leverage_max: float,
) -> PositionSizeResult:
    stop_distance = abs(entry_price - stop_loss)
    if entry_price <= 0:
        invalid_check = validate_leverage(notional=0.0, equity=max(equity, 1.0), leverage_max=leverage_max)
        return PositionSizeResult(False, 0.0, stop_distance, 0.0, 0.0, invalid_check, "entry_price_invalid")
    if stop_distance <= 0:
        invalid_check = validate_leverage(notional=0.0, equity=max(equity, 1.0), leverage_max=leverage_max)
        return PositionSizeResult(False, 0.0, stop_distance, 0.0, 0.0, invalid_check, "stop_distance_invalid")

    quantity_by_notional = position_notional_cap / entry_price
    quantity_by_loss = max_loss_per_trade / stop_distance
    quantity_by_leverage = (equity * leverage_max) / entry_price if equity > 0 else 0.0
    quantity = min(quantity_by_notional, quantity_by_loss, quantity_by_leverage)
    if quantity <= 0:
        invalid_check = validate_leverage(notional=0.0, equity=max(equity, 1.0), leverage_max=leverage_max)
        return PositionSizeResult(False, 0.0, stop_distance, 0.0, 0.0, invalid_check, "quantity_non_positive")

    notional_used = quantity * entry_price
    max_loss_at_stop = quantity * stop_distance
    leverage_check = validate_leverage(
        notional=notional_used,
        equity=equity,
        leverage_max=leverage_max,
    )
    if not leverage_check.valid:
        return PositionSizeResult(
            False,
            0.0,
            stop_distance,
            notional_used,
            max_loss_at_stop,
            leverage_check,
            leverage_check.rejection_reason,
        )

    return PositionSizeResult(
        True,
        quantity,
        stop_distance,
        notional_used,
        max_loss_at_stop,
        leverage_check,
        None,
    )
