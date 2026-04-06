"""Lifecycle helpers for orchestrator-facing components.

Lifecycle scope is intentionally narrow:
- initialize run-scoped resources
- register pipeline-facing components
- coordinate startup/shutdown cleanup

It is not:
- a process supervisor
- a scheduler
- a monitoring runtime
- a retry/restart policy engine
"""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from app.artifacts.artifact_manager import ArtifactManager
from app.artifacts.run_context import RunContext
from app.core.config import AppConfig


class StartStopComponent(Protocol):
    name: str

    async def start(self) -> None: ...

    async def stop(self) -> None: ...


class OrchestratorLifecycle:
    """Resource initialization and startup/shutdown coordination only."""

    def __init__(
        self,
        *,
        config: AppConfig,
        artifacts_base_path: Path | str,
        run_id: str | None = None,
    ) -> None:
        self.run_context = RunContext(base_path=artifacts_base_path, run_id=run_id)
        self.artifact_manager = ArtifactManager(self.run_context, config=config)
        self._components: list[StartStopComponent] = []
        self._started: list[StartStopComponent] = []

    def register(self, component: StartStopComponent) -> None:
        """Register a pipeline-facing component for lifecycle hooks only."""

        if any(existing.name == component.name for existing in self._components):
            raise ValueError(f"Component already registered: {component.name}")
        self._components.append(component)

    async def start(self) -> None:
        """Start registered components in registration order."""

        for component in self._components:
            await component.start()
            self._started.append(component)

    async def stop(self) -> None:
        """Stop started components in reverse order without supervision semantics."""

        while self._started:
            component = self._started.pop()
            await component.stop()


def build_artifact_manager(
    *,
    config: AppConfig,
    artifacts_base_path: Path | str,
    run_id: str | None = None,
) -> ArtifactManager:
    """Create a run-scoped artifact manager for pipeline use only."""

    return ArtifactManager(
        RunContext(base_path=artifacts_base_path, run_id=run_id),
        config=config,
    )
