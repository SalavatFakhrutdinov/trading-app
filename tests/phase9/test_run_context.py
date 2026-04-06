from __future__ import annotations

from app.artifacts.run_context import RunContext


def test_run_context_creates_unique_run_directory_and_paths(tmp_path) -> None:
    first = RunContext(base_path=tmp_path)
    second = RunContext(base_path=tmp_path)

    assert first.run_id != second.run_id
    assert first.run_path.exists()
    assert first.get_path("signals").name == "signals.jsonl"
    assert first.get_path("config").name == "config.yaml"
