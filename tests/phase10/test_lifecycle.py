from __future__ import annotations

from app.core.config import load_app_config
from app.orchestrator.lifecycle import OrchestratorLifecycle, build_artifact_manager


class _FakeComponent:
    def __init__(self, name: str, events: list[str]) -> None:
        self.name = name
        self._events = events

    async def start(self) -> None:
        self._events.append(f"start:{self.name}")

    async def stop(self) -> None:
        self._events.append(f"stop:{self.name}")


async def test_lifecycle_starts_and_stops_registered_components(tmp_path) -> None:
    config = load_app_config("configs/config.yaml")
    events: list[str] = []
    lifecycle = OrchestratorLifecycle(config=config, artifacts_base_path=tmp_path, run_id="lifecycle-run")
    lifecycle.register(_FakeComponent("a", events))
    lifecycle.register(_FakeComponent("b", events))

    await lifecycle.start()
    await lifecycle.stop()

    assert lifecycle.run_context.get_path("config").exists()
    assert events == ["start:a", "start:b", "stop:b", "stop:a"]


def test_lifecycle_scope_is_resource_oriented(tmp_path) -> None:
    config = load_app_config("configs/config.yaml")
    lifecycle = OrchestratorLifecycle(config=config, artifacts_base_path=tmp_path, run_id="scope-run")
    assert hasattr(lifecycle, "register")
    assert hasattr(lifecycle, "start")
    assert hasattr(lifecycle, "stop")
    assert not hasattr(lifecycle, "run_forever")
    assert not hasattr(lifecycle, "supervise")
    assert not hasattr(lifecycle, "schedule")


def test_build_artifact_manager_creates_run_scoped_manager(tmp_path) -> None:
    config = load_app_config("configs/config.yaml")
    manager = build_artifact_manager(config=config, artifacts_base_path=tmp_path, run_id="build-run")
    assert manager.run_context.run_id == "build-run"
    assert manager.run_context.get_path("config").exists()
