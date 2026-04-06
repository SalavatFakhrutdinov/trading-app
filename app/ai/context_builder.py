"""Validated AI advisory context built from canonical repository models."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.domain.decision import AIDecision
from app.domain.market import MarketState
from app.domain.order import Position
from app.domain.risk import Portfolio
from app.domain.signal import Signal
from app.domain.trade import Trade


class AIContext(BaseModel):
    """Internal validated context passed across the advisory AI layer."""

    model_config = ConfigDict(extra="forbid")

    signal: Signal
    market: MarketState
    portfolio: Portfolio
    recent_trades: tuple[Trade, ...] = ()
    recent_decisions: tuple[AIDecision, ...] = ()
    open_positions: tuple[Position, ...] = ()
    regime_summary: dict[str, Any] = Field(default_factory=dict)
    strategy_metadata: dict[str, Any] = Field(default_factory=dict)
    orderflow_summary: dict[str, Any] = Field(default_factory=dict)
    setup_tags: tuple[str, ...] = ()
    level_context: dict[str, Any] | None = None
    scenario_context: dict[str, Any] | None = None


def build_ai_context(
    *,
    signal: Signal,
    market: MarketState,
    portfolio: Portfolio | None,
    recent_trades: list[Trade] | tuple[Trade, ...] = (),
    recent_decisions: list[AIDecision] | tuple[AIDecision, ...] = (),
    regime_summary: dict[str, Any] | None = None,
    strategy_metadata: dict[str, Any] | None = None,
) -> AIContext:
    active_portfolio = portfolio or Portfolio(balance=0.0, equity=0.0, open_positions=[], max_drawdown=0.0)
    return AIContext(
        signal=signal,
        market=market,
        portfolio=active_portfolio,
        recent_trades=tuple(recent_trades),
        recent_decisions=tuple(recent_decisions),
        open_positions=tuple(active_portfolio.open_positions),
        regime_summary=regime_summary or {},
        strategy_metadata=strategy_metadata or dict(signal.metadata),
        orderflow_summary=_build_orderflow_summary(market),
        setup_tags=tuple(signal.setup_tags),
        level_context=_serialize_level_context(signal),
        scenario_context=_serialize_scenario_context(signal),
    )


def _build_orderflow_summary(market: MarketState) -> dict[str, Any]:
    return {
        "bid": market.bid,
        "ask": market.ask,
        "bid_depth": market.orderflow.get("bid_depth"),
        "ask_depth": market.orderflow.get("ask_depth"),
        "imbalance": market.orderflow.get("imbalance"),
        "delta": market.orderflow.get("delta"),
        "cumulative_volume_delta": market.orderflow.get("cumulative_volume_delta"),
        "liquidation_buy_volume": market.orderflow.get("liquidation_buy_volume"),
        "liquidation_sell_volume": market.orderflow.get("liquidation_sell_volume"),
    }


def _serialize_level_context(signal: Signal) -> dict[str, Any] | None:
    if signal.level_context is None:
        return None
    level = signal.level_context
    return {
        "price": level.level_price,
        "timeframe": level.timeframe,
        "type": level.level_type.value,
        "strength_score": level.strength_score,
        "zone_width_pct": level.zone_width_pct,
        "reaction_count": level.reaction_count,
        "days_since_touch": level.days_since_touch,
        "retest_type": level.retest_type.value,
        "is_extremum_level": level.is_extremum_level,
    }


def _serialize_scenario_context(signal: Signal) -> dict[str, Any] | None:
    if signal.scenario_context is None:
        return None
    scenario = signal.scenario_context
    return {
        "scenario": scenario.scenario.value,
        "impulse_confirmed": scenario.impulse_confirmed,
        "accumulation_confirmed": scenario.accumulation_confirmed,
        "room_to_target_pct": scenario.room_to_target_pct,
        "local_trend_aligned": scenario.local_trend_aligned,
        "global_trend_aligned": scenario.global_trend_aligned,
    }
