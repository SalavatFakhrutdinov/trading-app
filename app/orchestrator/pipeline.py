"""High-level orchestration pipeline."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Protocol

from app.artifacts.artifact_manager import ArtifactManager
from app.domain.decision import AIDecision
from app.domain.enums import OrderType
from app.domain.market import MarketState, OrderflowSnapshot
from app.domain.order import Order, Position
from app.domain.risk import Portfolio
from app.domain.signal import Signal
from app.domain.trade import Trade
from app.execution.execution_engine import BaseExecutionEngine, ExecutionResult, build_order_from_risk_decision
from app.execution.trade_manager import TradeLifecycleResult, TradeManager
from app.features.indicators import FeatureEngine, FeatureSnapshot
from app.orchestrator.handlers import (
    ai_stop_reason,
    execution_stop_reason,
    get_position_for_symbol,
    risk_stop_reason,
    signal_stop_reason,
    snapshot_positions,
    validate_market_input,
)
from app.risk.risk_manager import RiskDecision, RiskManager
from app.strategies.base_strategy import BaseStrategy


class BaseAIAgent(Protocol):
    async def decide(
        self,
        signal: Signal,
        market: MarketState,
        portfolio: Portfolio,
    ) -> AIDecision: ...


@dataclass(frozen=True, slots=True)
class PipelineInput:
    market: MarketState | None
    portfolio: Portfolio
    histories: Mapping[str, Sequence[MarketState]]
    btc_history: Sequence[MarketState] | None = None
    orderflow_snapshot: OrderflowSnapshot | None = None
    trades: Sequence[Mapping[str, Any]] = ()
    bid_levels: Sequence[tuple[float, float]] | None = None
    ask_levels: Sequence[tuple[float, float]] | None = None
    recent_trades: list[Trade] | None = None


@dataclass(frozen=True, slots=True)
class PipelineResult:
    features: FeatureSnapshot | None = None
    signal: Signal | None = None
    ai_decision: AIDecision | None = None
    risk_result: RiskDecision | None = None
    order: Order | None = None
    execution_result: ExecutionResult | None = None
    trade_lifecycle: TradeLifecycleResult | None = None
    trade: Trade | None = None
    stopped_stage: str | None = None
    rejection_reason: str | None = None

    @property
    def stopped(self) -> bool:
        return self.stopped_stage is not None


class TradingPipeline:
    """Thin async pipeline that coordinates already-implemented layers."""

    def __init__(
        self,
        *,
        feature_engine: FeatureEngine,
        strategy: BaseStrategy,
        ai_agent: BaseAIAgent,
        risk_manager: RiskManager,
        execution_engine: BaseExecutionEngine,
        artifact_manager: ArtifactManager,
        trade_manager: TradeManager | None = None,
    ) -> None:
        self._feature_engine = feature_engine
        self._strategy = strategy
        self._ai_agent = ai_agent
        self._risk_manager = risk_manager
        self._execution_engine = execution_engine
        self._artifact_manager = artifact_manager
        self._trade_manager = trade_manager or TradeManager()

    async def run(self, pipeline_input: PipelineInput) -> PipelineResult:
        market = pipeline_input.market
        reason = validate_market_input(market)
        if reason is not None or market is None:
            return PipelineResult(stopped_stage="market", rejection_reason=reason)

        features = self._compute_features(
            market=market,
            histories=pipeline_input.histories,
            orderflow_snapshot=pipeline_input.orderflow_snapshot,
            trades=pipeline_input.trades,
            bid_levels=pipeline_input.bid_levels,
            ask_levels=pipeline_input.ask_levels,
        )
        signal = self._strategy.generate_signal(
            market,
            pipeline_input.portfolio,
            histories=pipeline_input.histories,
            btc_history=pipeline_input.btc_history,
            orderflow_snapshot=pipeline_input.orderflow_snapshot,
            trades=pipeline_input.trades,
            bid_levels=pipeline_input.bid_levels,
            ask_levels=pipeline_input.ask_levels,
        )
        self._artifact_manager.log_signal(signal)
        stop_reason = signal_stop_reason(signal)
        if stop_reason is not None:
            self._artifact_manager.log_snapshot(
                market=market,
                portfolio=pipeline_input.portfolio,
                positions=pipeline_input.portfolio.open_positions,
                metadata={"stopped_stage": "strategy", "reason": stop_reason},
            )
            return PipelineResult(
                features=features,
                signal=signal,
                stopped_stage="strategy",
                rejection_reason=stop_reason,
            )

        ai_decision = await self._ai_agent.decide(
            signal,
            market,
            pipeline_input.portfolio,
            recent_trades=pipeline_input.recent_trades,
        )
        self._artifact_manager.log_ai_decision(ai_decision)
        stop_reason = ai_stop_reason(ai_decision)
        if stop_reason is not None:
            self._artifact_manager.log_snapshot(
                market=market,
                portfolio=pipeline_input.portfolio,
                positions=pipeline_input.portfolio.open_positions,
                metadata={"stopped_stage": "ai", "reason": stop_reason},
            )
            return PipelineResult(
                features=features,
                signal=signal,
                ai_decision=ai_decision,
                stopped_stage="ai",
                rejection_reason=stop_reason,
            )

        risk_result = self._risk_manager.assess(
            signal=signal,
            ai_decision=ai_decision,
            portfolio=pipeline_input.portfolio,
            market=market,
        )
        self._artifact_manager.log_risk(risk_result)
        stop_reason = risk_stop_reason(risk_result)
        if stop_reason is not None:
            self._artifact_manager.log_snapshot(
                market=market,
                portfolio=pipeline_input.portfolio,
                positions=pipeline_input.portfolio.open_positions,
                metadata={"stopped_stage": "risk", "reason": stop_reason},
            )
            return PipelineResult(
                features=features,
                signal=signal,
                ai_decision=ai_decision,
                risk_result=risk_result,
                stopped_stage="risk",
                rejection_reason=stop_reason,
            )

        order = build_order_from_risk_decision(risk_result, order_type=OrderType.MARKET)
        execution_result = await self._execution_engine.execute(order, market)
        self._artifact_manager.log_execution(execution_result)
        stop_reason = execution_stop_reason(execution_result)
        if stop_reason is not None:
            self._artifact_manager.log_snapshot(
                market=market,
                portfolio=pipeline_input.portfolio,
                positions=pipeline_input.portfolio.open_positions,
                metadata={"stopped_stage": "execution", "reason": stop_reason},
            )
            return PipelineResult(
                features=features,
                signal=signal,
                ai_decision=ai_decision,
                risk_result=risk_result,
                order=order,
                execution_result=execution_result,
                stopped_stage="execution",
                rejection_reason=stop_reason,
            )

        current_position = get_position_for_symbol(pipeline_input.portfolio, market.symbol)
        trade_lifecycle = self._trade_manager.process_execution(
            order=order,
            execution_result=execution_result,
            signal=signal,
            ai_decision=ai_decision,
            market=market,
            position=current_position,
        )
        if trade_lifecycle.trade is not None:
            self._artifact_manager.log_trade(trade_lifecycle.trade)
        self._artifact_manager.log_snapshot(
            market=market,
            portfolio=pipeline_input.portfolio,
            positions=snapshot_positions(
                pipeline_input.portfolio,
                updated_position=trade_lifecycle.position,
                symbol=market.symbol,
            ),
            metadata={"stopped_stage": None, "reason": None},
        )
        return PipelineResult(
            features=features,
            signal=signal,
            ai_decision=ai_decision,
            risk_result=risk_result,
            order=order,
            execution_result=execution_result,
            trade_lifecycle=trade_lifecycle,
            trade=trade_lifecycle.trade,
        )

    def _compute_features(
        self,
        *,
        market: MarketState,
        histories: Mapping[str, Sequence[MarketState]],
        orderflow_snapshot: OrderflowSnapshot | None,
        trades: Sequence[Mapping[str, Any]],
        bid_levels: Sequence[tuple[float, float]] | None,
        ask_levels: Sequence[tuple[float, float]] | None,
    ) -> FeatureSnapshot:
        market_history = list(histories.get("15m", ())) or [market]
        snapshot = orderflow_snapshot or OrderflowSnapshot(
            best_bid=market.bid,
            best_ask=market.ask,
            bid_depth=market.orderflow.get("bid_depth", 0.0),
            ask_depth=market.orderflow.get("ask_depth", 0.0),
            imbalance=market.orderflow.get("imbalance"),
            delta=market.orderflow.get("delta"),
            cumulative_volume_delta=market.orderflow.get("cumulative_volume_delta"),
            liquidation_buy_volume=market.orderflow.get("liquidation_buy_volume"),
            liquidation_sell_volume=market.orderflow.get("liquidation_sell_volume"),
        )
        return self._feature_engine.compute(
            market_history=market_history,
            orderflow_snapshot=snapshot,
            trades=trades,
            bid_levels=bid_levels,
            ask_levels=ask_levels,
        )
