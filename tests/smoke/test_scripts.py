from __future__ import annotations

import sys

from scripts import run_backtest, run_live, run_local, run_paper


async def test_script_entrypoints_import_and_run_without_crash(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(
        sys,
        "argv",
        ["run_local.py", "--artifacts-dir", str(tmp_path), "--run-id", "smoke-local"],
    )
    assert await run_local.main() == 0

    monkeypatch.setattr(
        sys,
        "argv",
        ["run_paper.py", "--artifacts-dir", str(tmp_path), "--run-id", "smoke-paper"],
    )
    assert await run_paper.main() == 0

    monkeypatch.setattr(
        sys,
        "argv",
        ["run_backtest.py", "--artifacts-dir", str(tmp_path), "--run-id", "smoke-backtest"],
    )
    assert await run_backtest.main() == 0

    monkeypatch.setattr(
        sys,
        "argv",
        ["run_live.py", "--artifacts-dir", str(tmp_path), "--run-id", "smoke-live"],
    )
    assert await run_live.main() == 0
