from __future__ import annotations

from datetime import datetime, timezone

from app.monitoring.tracing import PipelineTrace, TraceStore


def test_trace_store_keeps_recent_pipeline_traces() -> None:
    store = TraceStore(max_size=2)
    now = datetime.now(timezone.utc)
    store.add(PipelineTrace("r1", "ETHUSDT", now, now, ["market", "strategy"], "strategy", "flat_signal", "stopped"))
    store.add(PipelineTrace("r2", "BTCUSDT", now, now, ["market", "strategy", "ai"], "ai", "reject", "stopped"))
    store.add(PipelineTrace("r3", "SOLUSDT", now, now, ["market", "strategy", "ai", "risk"], None, None, "completed"))

    traces = store.recent()
    assert len(traces) == 2
    assert traces[0].run_id == "r2"
    assert traces[1].outcome == "completed"


def test_trace_store_is_observational_and_returns_copy() -> None:
    store = TraceStore(max_size=2)
    now = datetime.now(timezone.utc)
    store.add(PipelineTrace("r1", "ETHUSDT", now, now, ["market"], "market", "missing_market_input", "stopped"))
    recent = store.recent()
    recent.clear()
    assert len(store.recent()) == 1
