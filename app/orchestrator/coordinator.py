"""Application-level pipeline coordinator.

The coordinator is intentionally narrow:
- wires dependencies
- constructs pipeline input
- invokes the pipeline
- returns the structured pipeline result

It is not:
- a business-rules engine
- a runtime framework
- a supervision layer
- a monitoring or scheduling component
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime, timezone
from typing import Any, Protocol

from app.artifacts.artifact_manager import ArtifactManager
from app.domain.market import MarketState, OrderflowSnapshot
from app.domain.risk import Portfolio
from app.domain.trade import Trade
from app.execution.execution_engine import BaseExecutionEngine
from app.features.indicators import FeatureEngine
from app.orchestrator.pipeline import PipelineInput, PipelineResult, TradingPipeline
from app.risk.risk_manager import RiskManager
from app.strategies.base_strategy import BaseStrategy


class PipelineObserver(Protocol):
    def observe_pipeline_result(
        self,
        result: PipelineResult,
        *,
        run_id: str,
        symbol: str | None,
        started_at: datetime,
        finished_at: datetime,
    ) -> None: ...


class Coordinator:
    """Thin dependency-wiring and pipeline entrypoint only."""

    def __init__(
        self,
        *,
        feature_engine: FeatureEngine,
        strategy: BaseStrategy,
        ai_agent: Any,
        risk_manager: RiskManager,
        execution_engine: BaseExecutionEngine,
        artifact_manager: ArtifactManager,
        pipeline: TradingPipeline | None = None,
        monitoring_observer: PipelineObserver | None = None,
    ) -> None:
        self._artifact_manager = artifact_manager
        self._pipeline = pipeline or TradingPipeline(
            feature_engine=feature_engine,
            strategy=strategy,
            ai_agent=ai_agent,
            risk_manager=risk_manager,
            execution_engine=execution_engine,
            artifact_manager=artifact_manager,
        )
        self._monitoring_observer = monitoring_observer

    async def process_market_update(
        self,
        *,
        market: MarketState | None,
        portfolio: Portfolio,
        histories: Mapping[str, Sequence[MarketState]],
        btc_history: Sequence[MarketState] | None = None,
        orderflow_snapshot: OrderflowSnapshot | None = None,
        trades: Sequence[Mapping[str, Any]] = (),
        bid_levels: Sequence[tuple[float, float]] | None = None,
        ask_levels: Sequence[tuple[float, float]] | None = None,
        recent_trades: list[Trade] | None = None,
    ) -> PipelineResult:
        """Forward one normalized market update into the orchestrated pipeline."""

        started_at = datetime.now(timezone.utc)
        result = await self._pipeline.run(
            PipelineInput(
                market=market,
                portfolio=portfolio,
                histories=histories,
                btc_history=btc_history,
                orderflow_snapshot=orderflow_snapshot,
                trades=trades,
                bid_levels=bid_levels,
                ask_levels=ask_levels,
                recent_trades=recent_trades,
            )
        )
        if self._monitoring_observer is not None:
            self._monitoring_observer.observe_pipeline_result(
                result,
                run_id=self._artifact_manager.run_context.run_id,
                symbol=None if market is None else market.symbol,
                started_at=started_at,
                finished_at=datetime.now(timezone.utc),
            )
        return result
