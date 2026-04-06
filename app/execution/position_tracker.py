"""Position state update utilities.

Execution v1 does not support same-event position reversal. If an opposite-side
fill is larger than the current position, the tracker closes the existing
position and reports the residual quantity as unapplied. Opening the new
reversed position is an explicit upstream concern for a later phase.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.enums import OrderSide, PositionSide
from app.domain.market import MarketState
from app.domain.order import Order, Position
from app.execution.execution_engine import ExecutionResult


@dataclass(frozen=True, slots=True)
class PositionUpdate:
    position: Position | None
    status: str
    realized_pnl: float = 0.0
    closed_quantity: float = 0.0
    reversal_supported: bool = False
    reversal_required: bool = False
    residual_unapplied_quantity: float = 0.0


class PositionTracker:
    """State updater for canonical positions under v1 execution assumptions."""

    def apply_execution(
        self,
        *,
        position: Position | None,
        order: Order,
        execution_result: ExecutionResult,
    ) -> PositionUpdate:
        if execution_result.status != "filled" or execution_result.avg_fill_price is None:
            return PositionUpdate(position, "unchanged")

        fill_qty = execution_result.filled_quantity
        fill_price = execution_result.avg_fill_price
        fill_side = PositionSide.LONG if order.side is OrderSide.BUY else PositionSide.SHORT

        if position is None:
            new_position = Position(
                symbol=order.symbol,
                side=fill_side,
                entry_price=fill_price,
                quantity=fill_qty,
                stop_loss=order.stop_loss,
                take_profit=order.take_profit,
                opened_at=execution_result.timestamp,
            )
            return PositionUpdate(new_position, "opened")

        if position.side is fill_side:
            combined_qty = position.quantity + fill_qty
            avg_entry = ((position.entry_price * position.quantity) + (fill_price * fill_qty)) / combined_qty
            updated = position.model_copy(
                update={
                    "entry_price": avg_entry,
                    "quantity": combined_qty,
                    "stop_loss": order.stop_loss or position.stop_loss,
                    "take_profit": order.take_profit or position.take_profit,
                }
            )
            return PositionUpdate(updated, "increased")

        closed_qty = min(position.quantity, fill_qty)
        realized = _realized_pnl(position.side, position.entry_price, fill_price, closed_qty)
        remaining_qty = position.quantity - closed_qty
        residual_unapplied = max(0.0, fill_qty - closed_qty)
        if remaining_qty <= 0:
            return PositionUpdate(
                None,
                "closed",
                realized_pnl=realized,
                closed_quantity=closed_qty,
                reversal_required=residual_unapplied > 0,
                residual_unapplied_quantity=residual_unapplied,
            )

        updated = position.model_copy(update={"quantity": remaining_qty})
        return PositionUpdate(
            updated,
            "reduced",
            realized_pnl=realized,
            closed_quantity=closed_qty,
            residual_unapplied_quantity=0.0,
        )

    def mark_to_market(self, *, position: Position, market: MarketState) -> Position:
        current_price = market.close
        if position.side is PositionSide.LONG:
            unrealized = (current_price - position.entry_price) * position.quantity
        else:
            unrealized = (position.entry_price - current_price) * position.quantity
        return position.model_copy(update={"unrealized_pnl": unrealized})


def _realized_pnl(side: PositionSide, entry_price: float, exit_price: float, quantity: float) -> float:
    if side is PositionSide.LONG:
        return (exit_price - entry_price) * quantity
    return (entry_price - exit_price) * quantity
