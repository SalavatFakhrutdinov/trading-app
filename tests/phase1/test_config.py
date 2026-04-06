from __future__ import annotations

from pathlib import Path

import pytest

from app.core.config import load_app_config, load_telegram_config
from app.core.errors import ConfigurationError


def test_loads_main_config() -> None:
    config = load_app_config(Path("configs/config.yaml"))

    assert config.market.source == "bybit"
    assert config.risk.max_open_positions == 3
    assert config.ai.confidence_threshold == 0.60


def test_loads_telegram_config_separately() -> None:
    config = load_telegram_config(Path("configs/telegram.yaml"))

    assert config.telegram.enabled is True
    assert config.telegram.notifications.trade_closed is True


def test_invalid_config_raises_validation_error(tmp_path: Path) -> None:
    bad_config = tmp_path / "bad-config.yaml"
    bad_config.write_text("risk:\n  max_open_positions: 0\n", encoding="utf-8")

    with pytest.raises(ConfigurationError):
        load_app_config(bad_config)


def test_app_and_telegram_env_overrides_are_isolated(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("APP__RISK__MAX_OPEN_POSITIONS", "7")
    monkeypatch.setenv("TELEGRAM__ENABLED", "false")

    app_config = load_app_config(Path("configs/config.yaml"))
    telegram_config = load_telegram_config(Path("configs/telegram.yaml"))

    assert app_config.risk.max_open_positions == 7
    assert telegram_config.telegram.enabled is False
    assert app_config.ai.confidence_threshold == 0.60
