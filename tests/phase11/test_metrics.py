from __future__ import annotations

from app.monitoring.metrics import MetricsCollector


def test_metrics_collector_counts_and_snapshots() -> None:
    metrics = MetricsCollector()
    metrics.increment("market_updates_total")
    metrics.increment("market_updates_total")
    metrics.increment("signals_generated_total")
    metrics.increment_stop_reason("flat_signal")

    snapshot = metrics.snapshot()
    assert snapshot.counters["market_updates_total"] == 2
    assert snapshot.counters["signals_generated_total"] == 1
    assert snapshot.stop_reasons["flat_signal"] == 1


def test_metrics_snapshot_is_current_state_only_and_resettable() -> None:
    metrics = MetricsCollector()
    metrics.increment("execution_accepted_total")
    snapshot = metrics.snapshot()
    snapshot.counters["execution_accepted_total"] = 999
    assert metrics.get("execution_accepted_total") == 1

    metrics.reset()
    cleared = metrics.snapshot()
    assert cleared.counters == {}
    assert cleared.stop_reasons == {}
