"""Trade lifecycle orchestration from execution outcomes.

Execution v1 creates canonical closed ``Trade`` artifacts only on full
position close. Partial close/reduction events update the position state and
surface realized PnL incrementally, but do not emit a final trade artifact yet.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.decision import AIDecision
from app.domain.market import MarketState
from app.domain.order import Order, Position
from app.domain.signal import Signal
from app.domain.trade import Trade
from app.execution.execution_engine import ExecutionResult
from app.execution.position_tracker import PositionTracker


@dataclass(frozen=True, slots=True)
class TradeLifecycleResult:
    status: str
    position: Position | None
    trade: Trade | None = None
    realized_pnl: float = 0.0
    position_updated: bool = False
    trade_closed: bool = False
    trade_artifact_created: bool = False


class TradeManager:
    def __init__(self) -> None:
        self._tracker = PositionTracker()

    def process_execution(
        self,
        *,
        order: Order,
        execution_result: ExecutionResult,
        signal: Signal,
        ai_decision: AIDecision,
        market: MarketState,
        position: Position | None = None,
    ) -> TradeLifecycleResult:
        update = self._tracker.apply_execution(
            position=position,
            order=order,
            execution_result=execution_result,
        )
        if update.status == "unchanged":
            return TradeLifecycleResult("unchanged", position)
        if update.status in {"opened", "increased", "reduced"}:
            next_position = None if update.position is None else self._tracker.mark_to_market(position=update.position, market=market)
            return TradeLifecycleResult(
                update.status,
                next_position,
                realized_pnl=update.realized_pnl,
                position_updated=True,
            )
        if update.status == "closed" and position is not None and execution_result.avg_fill_price is not None:
            exit_price = execution_result.avg_fill_price
            pnl = update.realized_pnl
            pnl_percent = (pnl / (position.entry_price * update.closed_quantity) * 100) if position.entry_price > 0 else 0.0
            trade = Trade(
                symbol=order.symbol,
                entry_price=position.entry_price,
                exit_price=exit_price,
                quantity=update.closed_quantity,
                side=position.side,
                pnl=pnl,
                pnl_percent=pnl_percent,
                opened_at=position.opened_at,
                closed_at=execution_result.timestamp,
                signal=signal,
                ai_decision=ai_decision,
                market_snapshot=market,
            )
            return TradeLifecycleResult(
                "closed",
                None,
                trade=trade,
                realized_pnl=pnl,
                trade_closed=True,
                trade_artifact_created=True,
            )
        return TradeLifecycleResult(
            update.status,
            update.position,
            realized_pnl=update.realized_pnl,
            position_updated=update.position is not None,
        )
