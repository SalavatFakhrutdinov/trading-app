"""Structured health reporting for the application runtime.

Healthcheck is report-only. It aggregates readiness/availability signals into a
status summary and does not perform healing, supervision, retry, or runtime
control actions.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class HealthCheckResult:
    status: str
    checks: dict[str, bool]
    runtime_state: str | None = None


class HealthChecker:
    """Observational health reporter only.

    This class reports status; it never restarts components, triggers retries,
    or changes subsystem behavior.
    """

    def report(
        self,
        *,
        config_loaded: bool,
        orchestrator_initialized: bool,
        artifact_manager_initialized: bool,
        execution_engine_initialized: bool,
        runtime_state: str | None = None,
    ) -> HealthCheckResult:
        """Return a passive health summary with no corrective side effects."""

        checks = {
            "config_loaded": config_loaded,
            "orchestrator_initialized": orchestrator_initialized,
            "artifact_manager_initialized": artifact_manager_initialized,
            "execution_engine_initialized": execution_engine_initialized,
        }
        if runtime_state in {"failed", "stopped"}:
            status = "unhealthy"
        elif not config_loaded or not orchestrator_initialized:
            status = "unhealthy"
        elif runtime_state in {"starting", "stopping"}:
            status = "degraded"
        elif not artifact_manager_initialized or not execution_engine_initialized:
            status = "degraded"
        else:
            status = "healthy"
        return HealthCheckResult(status=status, checks=checks, runtime_state=runtime_state)
