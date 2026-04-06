"""Deterministic advisory prompt payload builder.

This builder defines the official external AI contract for the repository:
`APPROVE`, `ADJUST`, and `REJECT`. Legacy provider aliases are handled only in
the parser compatibility layer.
"""

from __future__ import annotations

from app.ai.context_builder import AIContext


def build_prompt_payload(context: AIContext) -> dict[str, object]:
    signal = context.signal
    market = context.market
    portfolio = context.portfolio
    return {
        "role": "ai_advisory_filter",
        "signal_summary": {
            "symbol": signal.symbol,
            "direction": signal.direction.value,
            "strength": signal.strength,
            "entry_price": signal.entry_price,
            "stop_loss": signal.stop_loss,
            "take_profit": signal.take_profit,
            "setup_tags": list(context.setup_tags),
        },
        "market_summary": {
            "symbol": market.symbol,
            "timeframe": market.timeframe,
            "timestamp": market.timestamp.isoformat(),
            "close": market.close,
            "volume": market.volume,
            "trend": market.trend.value if market.trend is not None else None,
            "volatility_regime": market.volatility_regime.value if market.volatility_regime is not None else None,
        },
        "level_context": context.level_context,
        "scenario_context": context.scenario_context,
        "regime_summary": context.regime_summary,
        "strategy_metadata": context.strategy_metadata,
        "orderflow_summary": context.orderflow_summary,
        "portfolio_summary": {
            "balance": portfolio.balance,
            "equity": portfolio.equity,
            "open_positions": len(context.open_positions),
            "max_drawdown": portfolio.max_drawdown,
        },
        "recent_trade_context": [
            {
                "symbol": trade.symbol,
                "side": trade.side.value,
                "pnl": trade.pnl,
                "pnl_percent": trade.pnl_percent,
            }
            for trade in context.recent_trades
        ],
        "recent_decision_context": [
            {
                "action": decision.action.value,
                "confidence": decision.confidence,
                "setup_score": decision.setup_score,
                "reject_reason": decision.reject_reason,
            }
            for decision in context.recent_decisions
        ],
        "response_schema": {
            "type": "json",
            "required": ["action", "confidence", "reasoning"],
            "optional": [
                "adjusted_entry",
                "adjusted_sl",
                "adjusted_tp",
                "setup_score",
                "reject_reason",
            ],
            "allowed_actions": ["APPROVE", "ADJUST", "REJECT"],
            "notes": (
                "The AI is advisory-only. It must not choose trade direction. "
                "Use APPROVE to accept the existing strategy setup, ADJUST to keep "
                "the setup but suggest price refinements, and REJECT to reject it."
            ),
        },
    }
