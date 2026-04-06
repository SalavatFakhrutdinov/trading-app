"""Thin local runtime entrypoint."""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.bootstrap import ApplicationRuntime, build_runtime


MODE_OVERRIDE: str | None = None


def build_script_runtime(
    *,
    mode_override: str | None = MODE_OVERRIDE,
    app_config_path: str = "configs/config.yaml",
    telegram_config_path: str = "configs/telegram.yaml",
    artifacts_base_path: str = "artifacts",
    run_id: str | None = None,
) -> ApplicationRuntime:
    return build_runtime(
        mode_override=mode_override,
        app_config_path=app_config_path,
        telegram_config_path=telegram_config_path,
        artifacts_base_path=artifacts_base_path,
        run_id=run_id,
    )


async def main(mode_override: str | None = MODE_OVERRIDE) -> int:
    parser = argparse.ArgumentParser(description="Run local trading runtime bootstrap")
    parser.add_argument("--config", default="configs/config.yaml")
    parser.add_argument("--telegram-config", default="configs/telegram.yaml")
    parser.add_argument("--artifacts-dir", default="artifacts")
    parser.add_argument("--run-id", default=None)
    args = parser.parse_args()

    runtime = build_script_runtime(
        mode_override=mode_override,
        app_config_path=args.config,
        telegram_config_path=args.telegram_config,
        artifacts_base_path=args.artifacts_dir,
        run_id=args.run_id,
    )
    await runtime.start()
    print(f"Runtime bootstrapped in mode={runtime.mode}")
    await runtime.stop()
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(asyncio.run(main()))
