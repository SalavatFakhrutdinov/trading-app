"""Thin backtest runtime entrypoint."""

from __future__ import annotations

import asyncio
import sys
from collections.abc import Sequence
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.run_local import build_script_runtime as _build_script_runtime
from scripts.run_local import main as _main

MODE_OVERRIDE = "backtest"


def build_script_runtime(**kwargs):
    return _build_script_runtime(mode_override=MODE_OVERRIDE, **kwargs)


async def main(argv: Sequence[str] | None = None) -> int:
    return await _main(MODE_OVERRIDE, argv)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(asyncio.run(main()))
