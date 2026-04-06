"""Thin orchestration helpers.

Handlers in this module perform flow control only. They do not implement
strategy, AI, risk, execution, or artifact business logic.

They may:
- map structured stage outputs to stop reasons
- select already-existing objects for downstream routing
- build simple orchestration-friendly views of current state

They must not:
- score setups
- re-run strategy filters
- reinterpret AI or risk decisions
- implement domain heuristics
"""

from __future__ import annotations

from collections.abc import Sequence

from app.domain.decision import AIDecision
from app.domain.enums import AIAction, SignalDirection
from app.domain.order import Position
from app.domain.risk import Portfolio
from app.domain.signal import Signal
from app.execution.execution_engine import ExecutionResult
from app.risk.risk_manager import RiskDecision


def validate_market_input(market: object | None) -> str | None:
    """Return a stop reason when the pipeline cannot proceed with market input."""

    if market is None:
        return "missing_market_input"
    return None


def signal_stop_reason(signal: Signal) -> str | None:
    """Map signal output into orchestration stop semantics only."""

    if signal.direction is SignalDirection.FLAT:
        return "flat_signal"
    return None


def ai_stop_reason(decision: AIDecision) -> str | None:
    """Map advisory AI output into orchestration stop semantics only."""

    if decision.action is AIAction.REJECT:
        return decision.reject_reason or "ai_rejected"
    return None


def risk_stop_reason(decision: RiskDecision) -> str | None:
    """Map risk output into orchestration stop semantics only."""

    if not decision.approved:
        return decision.rejection_reason or "risk_rejected"
    return None


def execution_stop_reason(result: ExecutionResult) -> str | None:
    """Map execution output into orchestration stop semantics only."""

    if not result.accepted or result.status == "rejected":
        return result.rejection_reason or "execution_rejected"
    return None


def get_position_for_symbol(portfolio: Portfolio, symbol: str) -> Position | None:
    """Return the first matching open position for the symbol, if any."""

    return next((position for position in portfolio.open_positions if position.symbol == symbol), None)


def snapshot_positions(
    portfolio: Portfolio,
    *,
    updated_position: Position | None = None,
    symbol: str | None = None,
) -> list[Position]:
    """Build a simple position list for artifact snapshots only."""

    positions = [
        position
        for position in portfolio.open_positions
        if symbol is None or position.symbol != symbol
    ]
    if updated_position is not None:
        positions.append(updated_position)
    return positions
