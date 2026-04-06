from __future__ import annotations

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
