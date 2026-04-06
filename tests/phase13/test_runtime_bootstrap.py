from __future__ import annotations

import asyncio

from app.core.bootstrap import build_runtime
from app.notifications.telegram.bot import FakeTelegramBotClient


def test_runtime_bootstrap_builds_component_graph_and_selects_mode(tmp_path) -> None:
    runtime = build_runtime(
        mode_override="paper",
        artifacts_base_path=tmp_path,
        run_id="paper-run",
        telegram_bot_client=FakeTelegramBotClient(),
    )
    assert runtime.mode == "paper"
    assert runtime.coordinator is not None
    assert runtime.execution_engine is not None
    assert runtime.lifecycle.artifact_manager is not None
    assert runtime.monitoring_observer is not None
    assert runtime.notification_handler is not None


def test_runtime_bootstrap_selects_backtest_and_live_modes(tmp_path) -> None:
    backtest_runtime = build_runtime(mode_override="backtest", artifacts_base_path=tmp_path, run_id="bt")
    live_runtime = build_runtime(mode_override="live", artifacts_base_path=tmp_path, run_id="lv")

    assert backtest_runtime.mode == "backtest"
    assert live_runtime.mode == "live"


async def test_runtime_start_and_graceful_shutdown_sets_service_state(tmp_path) -> None:
    runtime = build_runtime(artifacts_base_path=tmp_path, run_id="service-run")

    await runtime.start()
    assert runtime.state.value == "running"
    assert runtime.get_health().status == "healthy"

    runtime.request_shutdown(reason="test_shutdown")
    await runtime.serve()
    await runtime.stop()

    assert runtime.state.value == "stopped"


async def test_runtime_run_forever_waits_until_shutdown_requested(tmp_path) -> None:
    runtime = build_runtime(artifacts_base_path=tmp_path, run_id="serve-run")

    task = asyncio.create_task(runtime.run_forever())
    await asyncio.sleep(0.05)

    assert runtime.state.value == "running"
    assert not task.done()

    runtime.request_shutdown(reason="test_complete")
    assert await task == 0
    assert runtime.state.value == "stopped"


async def test_runtime_fails_fast_when_supervised_service_crashes(tmp_path) -> None:
    class _FailingService:
        name = "failing-service"

        async def run(self, shutdown_event) -> None:
            del shutdown_event
            raise RuntimeError("boom")

    runtime = build_runtime(artifacts_base_path=tmp_path, run_id="failing-run")
    runtime.register_service(_FailingService())

    exit_code = await runtime.run_forever()

    assert exit_code == 1
    assert runtime.state.value == "failed"


async def test_runtime_runs_without_telegram_credentials(tmp_path) -> None:
    runtime = build_runtime(artifacts_base_path=tmp_path, run_id="no-telegram")

    assert runtime.notification_handler is None

    task = asyncio.create_task(runtime.run_forever())
    await asyncio.sleep(0.05)
    runtime.request_shutdown(reason="test_complete")

    assert await task == 0


async def test_runtime_signal_like_shutdown_returns_expected_exit_code(tmp_path) -> None:
    runtime = build_runtime(artifacts_base_path=tmp_path, run_id="sigint-run")

    task = asyncio.create_task(runtime.run_forever())
    await asyncio.sleep(0.05)
    runtime.request_shutdown(reason="signal:sigint", exit_code=130)

    assert await task == 130


async def test_runtime_preserves_lifecycle_startup_and_reverse_shutdown_order(tmp_path) -> None:
    class _Component:
        def __init__(self, name: str, events: list[str]) -> None:
            self.name = name
            self._events = events

        async def start(self) -> None:
            self._events.append(f"start:{self.name}")

        async def stop(self) -> None:
            self._events.append(f"stop:{self.name}")

    events: list[str] = []
    runtime = build_runtime(artifacts_base_path=tmp_path, run_id="order-run")
    runtime.lifecycle.register(_Component("first", events))
    runtime.lifecycle.register(_Component("second", events))

    await runtime.start()
    await runtime.stop()

    assert events == ["start:first", "start:second", "stop:second", "stop:first"]
