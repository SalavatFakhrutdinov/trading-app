"""Pure Telegram message formatting.

This module is presentation only. It formats already-supplied structured data
into compact human-readable text and does not perform trading analytics,
decision-making, or recomputation of strategy/AI/risk meaning.
"""

from __future__ import annotations

from app.domain.decision import AIDecision
from app.domain.market import MarketState
from app.domain.signal import Signal
from app.domain.trade import Trade
from app.execution.execution_engine import ExecutionResult
from app.monitoring.healthcheck import HealthCheckResult
from app.risk.risk_manager import RiskDecision


def format_signal(signal: Signal, *, rr: float | None = None) -> str:
    """Format a signal using already-supplied fields only."""

    scenario = signal.scenario_context.scenario.value if signal.scenario_context is not None else "n/a"
    trend = signal.metadata.get("trend", "n/a")
    tags = ", ".join(signal.setup_tags) if signal.setup_tags else "none"
    lines = [f"Signal {signal.symbol}"]
    if rr is not None:
        lines.append(f"RR: {rr:.2f}")
    lines.extend(
        [
            f"Direction: {signal.direction.value}",
            f"Scenario: {scenario}",
            f"Trend: {trend}",
            f"Entry: {signal.entry_price:.2f} | SL: {signal.stop_loss:.2f} | TP: {signal.take_profit:.2f}",
            f"Strength: {signal.strength:.2f}",
            f"Tags: {tags}",
        ]
    )
    return "\n".join(lines)


def format_ai_decision(decision: AIDecision) -> str:
    """Format an advisory AI decision without reinterpretation."""

    lines = [
        f"AI Decision: {decision.action.value}",
        f"Confidence: {decision.confidence:.2f}",
        f"Reasoning: {decision.reasoning}",
    ]
    if decision.setup_score is not None:
        lines.append(f"Setup Score: {decision.setup_score:.2f}")
    if decision.adjusted_entry is not None:
        lines.append(f"Adjusted Entry: {decision.adjusted_entry:.2f}")
    if decision.adjusted_sl is not None:
        lines.append(f"Adjusted SL: {decision.adjusted_sl:.2f}")
    if decision.adjusted_tp is not None:
        lines.append(f"Adjusted TP: {decision.adjusted_tp:.2f}")
    if decision.reject_reason:
        lines.append(f"Reject Reason: {decision.reject_reason}")
    return "\n".join(lines)


def format_trade_opened(execution_result: ExecutionResult, risk_result: RiskDecision | None = None) -> str:
    """Format a trade-opened notification from execution/risk outputs only."""

    order = execution_result.order
    lines = [
        f"Trade Opened: {order.symbol}",
        f"Side: {order.side.value}",
        f"Mode: {execution_result.execution_mode}",
        f"Filled Qty: {execution_result.filled_quantity:.4f}",
        f"Avg Fill: {execution_result.avg_fill_price:.2f}" if execution_result.avg_fill_price is not None else "Avg Fill: n/a",
    ]
    if risk_result is not None and risk_result.rr_validation is not None and risk_result.rr_validation.raw_rr is not None:
        lines.append(f"RR: {risk_result.rr_validation.raw_rr:.2f}")
    return "\n".join(lines)


def format_trade_closed(trade: Trade) -> str:
    """Format a closed-trade notification from canonical trade fields only."""

    return (
        f"Trade Closed: {trade.symbol}\n"
        f"Side: {trade.side.value}\n"
        f"Entry: {trade.entry_price:.2f} | Exit: {trade.exit_price:.2f}\n"
        f"Quantity: {trade.quantity:.4f}\n"
        f"PnL: {trade.pnl:.2f} ({trade.pnl_percent:.2f}%)"
    )


def format_health_summary(result: HealthCheckResult) -> str:
    """Format a passive health summary from supplied healthcheck output."""

    checks = ", ".join(f"{name}={'ok' if ok else 'fail'}" for name, ok in sorted(result.checks.items()))
    return f"Health: {result.status}\nChecks: {checks}"


def format_market_snapshot(market: MarketState) -> str:
    """Format a compact market snapshot without interpretation."""

    return (
        f"{market.symbol} {market.timeframe}\n"
        f"O:{market.open:.2f} H:{market.high:.2f} L:{market.low:.2f} C:{market.close:.2f}"
    )
