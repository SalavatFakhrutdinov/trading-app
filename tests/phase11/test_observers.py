from __future__ import annotations

from datetime import datetime, timezone

from app.domain.decision import AIDecision
from app.domain.enums import AIAction, OrderSide, OrderType, SignalDirection
from app.domain.market import MarketState
from app.domain.order import Order
from app.domain.signal import Signal
from app.execution.execution_engine import ExecutionResult
from app.monitoring.metrics import MetricsCollector
from app.monitoring.observers import MonitoringObserver
from app.monitoring.tracing import TraceStore
from app.orchestrator.pipeline import PipelineResult
from app.risk.risk_manager import RiskDecision


def _signal(direction: SignalDirection = SignalDirection.LONG) -> Signal:
    return Signal(
        symbol="ETHUSDT",
        timestamp=datetime.now(timezone.utc),
        direction=direction,
        strength=0.8,
        entry_price=100,
        stop_loss=95 if direction is SignalDirection.LONG else 105 if direction is SignalDirection.SHORT else 100,
        take_profit=115 if direction is SignalDirection.LONG else 90 if direction is SignalDirection.SHORT else 100,
        metadata={},
        setup_tags=[],
    )


def test_monitoring_observer_updates_metrics_and_traces_passively() -> None:
    metrics = MetricsCollector()
    traces = TraceStore()
    observer = MonitoringObserver(metrics=metrics, traces=traces)
    signal = _signal()
    ai = AIDecision(action=AIAction.APPROVE, confidence=0.9, reasoning="ok")
    risk = RiskDecision(
        approved=True,
        rejection_reason=None,
        signal=signal,
        ai_decision=ai,
        quantity=1,
        adjusted_entry=signal.entry_price,
        adjusted_sl=signal.stop_loss,
        adjusted_tp=signal.take_profit,
    )
    order = Order(symbol="ETHUSDT", side=OrderSide.BUY, type=OrderType.MARKET, quantity=1, timestamp=signal.timestamp)
    execution = ExecutionResult(True, "filled", 1, 100.0, "paper", order)
    started = datetime.now(timezone.utc)
    finished = datetime.now(timezone.utc)

    observer.observe_pipeline_result(
        PipelineResult(signal=signal, ai_decision=ai, risk_result=risk, execution_result=execution),
        run_id="run-1",
        symbol="ETHUSDT",
        started_at=started,
        finished_at=finished,
    )
    snapshot = metrics.snapshot()
    assert snapshot.counters["market_updates_total"] == 1
    assert snapshot.counters["signals_generated_total"] == 1
    assert snapshot.counters["ai_approved_total"] == 1
    assert snapshot.counters["risk_approved_total"] == 1
    assert snapshot.counters["execution_accepted_total"] == 1
    assert traces.recent()[0].stages_entered == ["market", "strategy", "ai", "risk", "execution"]
