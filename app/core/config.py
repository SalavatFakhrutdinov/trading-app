"""Typed configuration loading for the trading system."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, TypeVar

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.core.errors import ConfigurationError


class BaseConfigModel(BaseModel):
    """Shared base model for config objects."""

    model_config = ConfigDict(extra="forbid")


class MarketConfig(BaseConfigModel):
    source: str = "bybit"
    symbols_mode: str = "top100"
    min_24h_volume_usd: float = Field(default=30_000_000, ge=0)
    anchor_symbols: list[str] = Field(default_factory=lambda: ["BTCUSDT"])


class OrderflowConfig(BaseConfigModel):
    enabled: bool = True
    sources: list[str] = Field(default_factory=list)
    fallback: list[str] = Field(default_factory=list)


class StrategyConfig(BaseConfigModel):
    strong_levels_from: str = "D1"
    false_breakout_window_min: int = Field(default=60, ge=1)
    false_breakout_window_max: int = Field(default=120, ge=1)
    near_retest_days: int = Field(default=7, ge=0)
    min_rr: float = Field(default=3.0, gt=0)
    abnormal_bar_atr_threshold: float = Field(default=2.5, gt=0)


class RiskConfig(BaseConfigModel):
    max_open_positions: int = Field(default=3, ge=1)
    position_notional_pct: float = Field(default=0.02, gt=0, le=1)
    risk_pct_of_position: float = Field(default=0.10, gt=0, le=1)
    leverage_max: float = Field(default=10, gt=0)
    min_rr: float = Field(default=3.0, gt=0)
    move_sl_to_breakeven_at_rr: float = Field(default=2.0, gt=0)
    trailing_stop_enabled: bool = True


class AIConfig(BaseConfigModel):
    enabled: bool = True
    role: str = "ranking_and_filter"
    confidence_threshold: float = Field(default=0.60, ge=0, le=1)
    timeout_seconds: float = Field(default=5.0, gt=0)
    memory_size: int = Field(default=50, ge=1)
    model_name: str = "mock"
    strict_json: bool = True


class LoggingConfig(BaseConfigModel):
    level: str = "INFO"


class ExecutionConfig(BaseConfigModel):
    mode: str = "paper"
    default_slippage_bps: float = Field(default=5.0, ge=0)
    default_fee_bps: float = Field(default=5.0, ge=0)
    allow_partial_fills: bool = True


class MonitoringConfig(BaseConfigModel):
    enabled: bool = True
    collect_metrics: bool = True
    collect_traces: bool = True
    healthcheck_enabled: bool = True
    trace_history_size: int = Field(default=100, ge=1)


class BybitConfig(BaseConfigModel):
    ws_public_url: str = "wss://stream.bybit.com/v5/public/linear"
    rest_url: str = "https://api.bybit.com"
    orderbook_depth: int = Field(default=50, ge=1)
    reconnect_max_attempts: int | None = Field(default=None, ge=1)
    reconnect_base_delay_seconds: float = Field(default=1.0, ge=0)
    request_timeout_seconds: float = Field(default=10.0, gt=0)
    screener_cache_ttl_seconds: int = Field(default=300, ge=1)
    trade_buffer_size: int = Field(default=500, ge=1)
    liquidation_window_seconds: int = Field(default=300, ge=1)


class TradingViewWebhookConfig(BaseConfigModel):
    enabled: bool = True
    route_path: str = "/webhook"
    secret: str | None = None


class FeatureIndicatorsConfig(BaseConfigModel):
    sma_fast_period: int = Field(default=50, ge=1)
    sma_slow_period: int = Field(default=200, ge=1)
    atr_period: int = Field(default=14, ge=1)
    abnormal_bar_threshold: float = Field(default=2.5, gt=0)


class FeatureVolatilityConfig(BaseConfigModel):
    lookback: int = Field(default=20, ge=2)
    contraction_ratio: float = Field(default=0.8, gt=0)
    expansion_ratio: float = Field(default=1.2, gt=0)


class FeatureAccumulationConfig(BaseConfigModel):
    lookback: int = Field(default=20, ge=2)
    level_tolerance_pct: float = Field(default=0.0025, gt=0)
    narrow_range_threshold_pct: float = Field(default=0.01, gt=0)
    min_touches: int = Field(default=3, ge=1)


class FeatureOrderflowConfig(BaseConfigModel):
    imbalance_depth: int = Field(default=10, ge=1)
    large_trade_threshold_notional: float = Field(default=100_000, gt=0)
    liquidity_cluster_threshold: float = Field(default=50_000, gt=0)
    burst_trade_count: int = Field(default=8, ge=1)
    burst_volume_threshold: float = Field(default=250_000, gt=0)


class FeaturesConfig(BaseConfigModel):
    indicators: FeatureIndicatorsConfig = Field(default_factory=FeatureIndicatorsConfig)
    volatility: FeatureVolatilityConfig = Field(default_factory=FeatureVolatilityConfig)
    accumulation: FeatureAccumulationConfig = Field(default_factory=FeatureAccumulationConfig)
    orderflow: FeatureOrderflowConfig = Field(default_factory=FeatureOrderflowConfig)


class AppConfig(BaseConfigModel):
    market: MarketConfig = Field(default_factory=MarketConfig)
    orderflow: OrderflowConfig = Field(default_factory=OrderflowConfig)
    strategy: StrategyConfig = Field(default_factory=StrategyConfig)
    risk: RiskConfig = Field(default_factory=RiskConfig)
    ai: AIConfig = Field(default_factory=AIConfig)
    execution: ExecutionConfig = Field(default_factory=ExecutionConfig)
    monitoring: MonitoringConfig = Field(default_factory=MonitoringConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)
    bybit: BybitConfig = Field(default_factory=BybitConfig)
    tradingview: TradingViewWebhookConfig = Field(default_factory=TradingViewWebhookConfig)
    features: FeaturesConfig = Field(default_factory=FeaturesConfig)


class TelegramNotificationsConfig(BaseConfigModel):
    signal_detected: bool = True
    ai_decision: bool = True
    trade_opened: bool = True
    trade_closed: bool = True
    health_summary: bool = False


class TelegramSettings(BaseConfigModel):
    enabled: bool = True
    bot_token: str = ""
    chat_id: str = ""
    notifications: TelegramNotificationsConfig = Field(
        default_factory=TelegramNotificationsConfig
    )
    include_chart: bool = True


class TelegramConfig(BaseConfigModel):
    telegram: TelegramSettings = Field(default_factory=TelegramSettings)


ConfigModelT = TypeVar("ConfigModelT", bound=BaseConfigModel)


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise ConfigurationError(f"Configuration file not found: {path}")

    try:
        with path.open("r", encoding="utf-8") as handle:
            data = yaml.safe_load(handle) or {}
    except yaml.YAMLError as exc:
        raise ConfigurationError(f"Invalid YAML in {path}: {exc}") from exc

    if not isinstance(data, dict):
        raise ConfigurationError(f"Configuration root must be a mapping: {path}")
    return data


def _parse_env_value(raw_value: str) -> Any:
    lowered = raw_value.strip().lower()
    if lowered in {"true", "false"}:
        return lowered == "true"

    for caster in (int, float):
        try:
            return caster(raw_value)
        except ValueError:
            continue

    if raw_value.startswith("[") or raw_value.startswith("{"):
        try:
            return yaml.safe_load(raw_value)
        except yaml.YAMLError:
            return raw_value

    return raw_value


def _deep_set(target: dict[str, Any], keys: list[str], value: Any) -> None:
    current = target
    for key in keys[:-1]:
        node = current.get(key)
        if not isinstance(node, dict):
            node = {}
            current[key] = node
        current = node
    current[keys[-1]] = value


def _apply_env_overrides(
    base: dict[str, Any], *, env_prefix: str, nested_root: str | None = None
) -> dict[str, Any]:
    merged = dict(base)
    root_target = merged
    if nested_root is not None:
        nested = merged.get(nested_root)
        if not isinstance(nested, dict):
            nested = {}
            merged[nested_root] = nested
        root_target = nested

    prefix = f"{env_prefix}__"
    for key, raw_value in os.environ.items():
        if not key.startswith(prefix):
            continue
        path = [part.lower() for part in key.removeprefix(prefix).split("__") if part]
        if path:
            _deep_set(root_target, path, _parse_env_value(raw_value))
    return merged


def _load_config_model(
    model_type: type[ConfigModelT],
    path: str | Path,
    *,
    env_prefix: str,
    nested_root: str | None = None,
) -> ConfigModelT:
    config_path = Path(path)
    raw_config = _read_yaml(config_path)
    merged = _apply_env_overrides(raw_config, env_prefix=env_prefix, nested_root=nested_root)
    try:
        return model_type.model_validate(merged)
    except ValidationError as exc:
        raise ConfigurationError(f"Invalid configuration in {config_path}: {exc}") from exc


def load_app_config(path: str | Path = "configs/config.yaml") -> AppConfig:
    """Load the main application configuration."""

    return _load_config_model(AppConfig, path, env_prefix="APP")


def load_telegram_config(path: str | Path = "configs/telegram.yaml") -> TelegramConfig:
    """Load the Telegram configuration from a dedicated file."""

    return _load_config_model(
        TelegramConfig,
        path,
        env_prefix="TELEGRAM",
        nested_root="telegram",
    )
