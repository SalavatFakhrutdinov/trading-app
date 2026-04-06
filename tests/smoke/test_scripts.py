from __future__ import annotations

import asyncio
from unittest.mock import patch

from scripts import run_backtest, run_live, run_local, run_paper


async def test_script_entrypoints_import_and_run_without_crash(tmp_path) -> None:
    local_runtime = run_local.build_script_runtime(artifacts_base_path=tmp_path, run_id="smoke-local")
    with patch.object(run_local, "build_script_runtime", return_value=local_runtime):
        local_task = asyncio.create_task(
            run_local.main(argv=["--artifacts-dir", str(tmp_path), "--run-id", "smoke-local"])
        )
        await asyncio.sleep(0.05)
        local_runtime.request_shutdown(reason="smoke_test")
        assert await local_task == 0

    paper_runtime = run_paper.build_script_runtime(artifacts_base_path=tmp_path, run_id="smoke-paper")
    with patch.object(run_local, "build_script_runtime", return_value=paper_runtime):
        paper_task = asyncio.create_task(
            run_paper.main(argv=["--artifacts-dir", str(tmp_path), "--run-id", "smoke-paper"])
        )
        await asyncio.sleep(0.05)
        paper_runtime.request_shutdown(reason="smoke_test")
        assert await paper_task == 0

    backtest_runtime = run_backtest.build_script_runtime(
        artifacts_base_path=tmp_path,
        run_id="smoke-backtest",
    )
    with patch.object(run_local, "build_script_runtime", return_value=backtest_runtime):
        backtest_task = asyncio.create_task(
            run_backtest.main(argv=["--artifacts-dir", str(tmp_path), "--run-id", "smoke-backtest"])
        )
        await asyncio.sleep(0.05)
        backtest_runtime.request_shutdown(reason="smoke_test")
        assert await backtest_task == 0

    live_runtime = run_live.build_script_runtime(artifacts_base_path=tmp_path, run_id="smoke-live")
    with patch.object(run_local, "build_script_runtime", return_value=live_runtime):
        live_task = asyncio.create_task(
            run_live.main(argv=["--artifacts-dir", str(tmp_path), "--run-id", "smoke-live"])
        )
        await asyncio.sleep(0.05)
        live_runtime.request_shutdown(reason="smoke_test")
        assert await live_task == 0
