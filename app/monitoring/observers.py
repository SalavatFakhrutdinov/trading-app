"""Passive monitoring observers for pipeline results."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Protocol

from app.domain.decision import AIDecision
from app.domain.enums import AIAction, SignalDirection
from app.execution.execution_engine import ExecutionResult
from app.monitoring.metrics import MetricsCollector
from app.monitoring.tracing import PipelineTrace, TraceStore
from app.risk.risk_manager import RiskDecision

if TYPE_CHECKING:
    from app.orchestrator.pipeline import PipelineResult


class PipelineObserver(Protocol):
    def observe_pipeline_result(
        self,
        result: "PipelineResult",
        *,
        run_id: str,
        symbol: str | None,
        started_at: datetime,
        finished_at: datetime,
    ) -> None: ...


class MonitoringObserver:
    """Passive observer that updates metrics and traces from pipeline outputs."""

    def __init__(
        self,
        *,
        metrics: MetricsCollector | None = None,
        traces: TraceStore | None = None,
        metrics_enabled: bool = True,
        traces_enabled: bool = True,
    ) -> None:
        self._metrics = metrics or MetricsCollector()
        self._traces = traces or TraceStore()
        self._metrics_enabled = metrics_enabled
        self._traces_enabled = traces_enabled

    @property
    def metrics(self) -> MetricsCollector:
        return self._metrics

    @property
    def traces(self) -> TraceStore:
        return self._traces

    def observe_signal(self, signal) -> None:
        if not self._metrics_enabled:
            return
        self._metrics.increment("signals_generated_total")
        if signal.direction is SignalDirection.FLAT:
            self._metrics.increment("flat_signals_total")

    def observe_ai_decision(self, ai_decision: AIDecision) -> None:
        if not self._metrics_enabled:
            return
        if ai_decision.action is AIAction.APPROVE:
            self._metrics.increment("ai_approved_total")
        elif ai_decision.action is AIAction.ADJUST:
            self._metrics.increment("ai_adjusted_total")
        elif ai_decision.action is AIAction.REJECT:
            self._metrics.increment("ai_rejected_total")

    def observe_risk_result(self, risk_result: RiskDecision) -> None:
        if not self._metrics_enabled:
            return
        self._metrics.increment(
            "risk_approved_total" if risk_result.approved else "risk_rejected_total"
        )

    def observe_execution_result(self, execution_result: ExecutionResult) -> None:
        if not self._metrics_enabled:
            return
        self._metrics.increment(
            "execution_accepted_total"
            if execution_result.accepted and execution_result.status != "rejected"
            else "execution_rejected_total"
        )

    def observe_pipeline_result(
        self,
        result: "PipelineResult",
        *,
        run_id: str,
        symbol: str | None,
        started_at: datetime,
        finished_at: datetime,
    ) -> None:
        if self._metrics_enabled:
            self._metrics.increment("market_updates_total")
            if result.signal is not None:
                self.observe_signal(result.signal)
            if result.ai_decision is not None:
                self.observe_ai_decision(result.ai_decision)
            if result.risk_result is not None:
                self.observe_risk_result(result.risk_result)
            if result.execution_result is not None:
                self.observe_execution_result(result.execution_result)
            if result.trade is not None:
                self._metrics.increment("trades_closed_total")
            self._metrics.increment_stop_reason(result.rejection_reason)

        if self._traces_enabled:
            self._traces.add(
                PipelineTrace(
                    run_id=run_id,
                    symbol=symbol,
                    started_at=started_at,
                    finished_at=finished_at,
                    stages_entered=_stages_entered(result),
                    stopped_stage=result.stopped_stage,
                    stop_reason=result.rejection_reason,
                    outcome="stopped" if result.stopped else "completed",
                )
            )


def _stages_entered(result: "PipelineResult") -> list[str]:
    stages = ["market"]
    if result.features is not None:
        stages.append("features")
    if result.signal is not None:
        stages.append("strategy")
    if result.ai_decision is not None:
        stages.append("ai")
    if result.risk_result is not None:
        stages.append("risk")
    if result.execution_result is not None:
        stages.append("execution")
    if result.trade_lifecycle is not None:
        stages.append("trade")
    return stages
