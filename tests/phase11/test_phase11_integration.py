from __future__ import annotations

from datetime import datetime, timezone

from app.artifacts.artifact_manager import ArtifactManager
from app.artifacts.run_context import RunContext
from app.core.config import load_app_config
from app.domain.risk import Portfolio
from app.domain.market import MarketState
from app.monitoring.metrics import MetricsCollector
from app.monitoring.observers import MonitoringObserver
from app.monitoring.tracing import TraceStore
from app.orchestrator.coordinator import Coordinator
from app.orchestrator.pipeline import PipelineResult


class _SpyPipeline:
    async def run(self, pipeline_input) -> PipelineResult:
        signal = None
        return PipelineResult(stopped_stage="strategy", rejection_reason="flat_signal", signal=signal)


async def test_phase11_monitoring_integrates_with_coordinator_passively(tmp_path) -> None:
    config = load_app_config("configs/config.yaml")
    metrics = MetricsCollector()
    traces = TraceStore()
    observer = MonitoringObserver(metrics=metrics, traces=traces)
    coordinator = Coordinator(
        feature_engine=object(),
        strategy=object(),
        ai_agent=object(),
        risk_manager=object(),
        execution_engine=object(),
        artifact_manager=ArtifactManager(RunContext(base_path=tmp_path, run_id="monitor-run"), config=config),
        pipeline=_SpyPipeline(),
        monitoring_observer=observer,
    )
    market = MarketState(
        timestamp=datetime.now(timezone.utc),
        symbol="ETHUSDT",
        timeframe="15m",
        open=100,
        high=101,
        low=99,
        close=100,
        volume=1000,
    )
    result = await coordinator.process_market_update(
        market=market,
        portfolio=Portfolio(balance=10_000, equity=10_000, open_positions=[], max_drawdown=0),
        histories={"15m": [market], "D1": [market], "H4": [market], "H1": [market]},
    )
    assert result.stopped_stage == "strategy"
    assert metrics.snapshot().counters["market_updates_total"] == 1
    assert metrics.snapshot().stop_reasons["flat_signal"] == 1
    assert traces.recent()[0].run_id == "monitor-run"
