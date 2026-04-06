from __future__ import annotations

from app.monitoring.healthcheck import HealthChecker


def test_healthcheck_reports_healthy_degraded_and_unhealthy() -> None:
    checker = HealthChecker()
    healthy = checker.report(
        config_loaded=True,
        orchestrator_initialized=True,
        artifact_manager_initialized=True,
        execution_engine_initialized=True,
        runtime_state="running",
    )
    degraded = checker.report(
        config_loaded=True,
        orchestrator_initialized=True,
        artifact_manager_initialized=False,
        execution_engine_initialized=True,
        runtime_state="starting",
    )
    unhealthy = checker.report(
        config_loaded=False,
        orchestrator_initialized=True,
        artifact_manager_initialized=True,
        execution_engine_initialized=True,
        runtime_state="failed",
    )
    assert healthy.status == "healthy"
    assert degraded.status == "degraded"
    assert unhealthy.status == "unhealthy"
    assert healthy.runtime_state == "running"


def test_healthcheck_api_is_report_only() -> None:
    checker = HealthChecker()
    result = checker.report(
        config_loaded=True,
        orchestrator_initialized=True,
        artifact_manager_initialized=True,
        execution_engine_initialized=True,
        runtime_state="running",
    )
    assert result.checks["config_loaded"] is True
    assert not hasattr(checker, "restart")
    assert not hasattr(checker, "heal")
    assert not hasattr(checker, "supervise")
