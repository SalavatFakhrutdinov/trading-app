from __future__ import annotations

from scripts import run_backtest, run_live, run_local, run_paper


def test_run_scripts_import_and_resolve_modes(tmp_path) -> None:
    local_runtime = run_local.build_script_runtime(artifacts_base_path=tmp_path, run_id="local")
    paper_runtime = run_paper.build_script_runtime(artifacts_base_path=tmp_path, run_id="paper")
    backtest_runtime = run_backtest.build_script_runtime(artifacts_base_path=tmp_path, run_id="backtest")
    live_runtime = run_live.build_script_runtime(artifacts_base_path=tmp_path, run_id="live")

    assert local_runtime.mode == "paper"
    assert paper_runtime.mode == "paper"
    assert backtest_runtime.mode == "backtest"
    assert live_runtime.mode == "live"
