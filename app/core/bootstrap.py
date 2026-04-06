"""Thin runtime bootstrap wiring.

This module centralizes dependency composition so scripts remain thin entrypoints.
It wires existing layers together and does not add business logic.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.ai.agent import AIAgent
from app.ai.model_client import BaseModelClient, MockModelClient
from app.core.config import AppConfig, TelegramConfig, load_app_config, load_telegram_config
from app.execution.execution_engine import BaseExecutionEngine, get_execution_engine
from app.features.indicators import FeatureEngine
from app.monitoring.healthcheck import HealthChecker
from app.monitoring.metrics import MetricsCollector
from app.monitoring.observers import MonitoringObserver
from app.monitoring.tracing import TraceStore
from app.notifications.events_handler import NotificationEventsHandler
from app.notifications.telegram.bot import HTTPTelegramBotClient, TelegramBotClient
from app.notifications.telegram.notifier import TelegramNotifier
from app.orchestrator.coordinator import Coordinator
from app.orchestrator.lifecycle import OrchestratorLifecycle
from app.risk.risk_manager import RiskManager
from app.strategies.strategy_router import StrategyRouter


@dataclass(slots=True)
class ApplicationRuntime:
    """Ready-to-run application graph for scripts and packaging layers."""

    mode: str
    config: AppConfig
    telegram_config: TelegramConfig
    lifecycle: OrchestratorLifecycle
    coordinator: Coordinator
    execution_engine: BaseExecutionEngine
    monitoring_observer: MonitoringObserver | None
    notification_handler: NotificationEventsHandler | None
    health_checker: HealthChecker

    async def start(self) -> None:
        await self.lifecycle.start()

    async def stop(self) -> None:
        await self.lifecycle.stop()


def build_runtime(
    *,
    mode_override: str | None = None,
    app_config_path: str | Path = "configs/config.yaml",
    telegram_config_path: str | Path = "configs/telegram.yaml",
    artifacts_base_path: str | Path = "artifacts",
    run_id: str | None = None,
    model_client: BaseModelClient | None = None,
    telegram_bot_client: TelegramBotClient | None = None,
    broker_client: Any = None,
) -> ApplicationRuntime:
    """Build the runtime dependency graph without starting background control flow."""

    config = load_app_config(app_config_path)
    if mode_override is not None:
        config = config.model_copy(
            update={
                "execution": config.execution.model_copy(update={"mode": mode_override}),
            }
        )
    telegram_config = load_telegram_config(telegram_config_path)

    lifecycle = OrchestratorLifecycle(
        config=config,
        artifacts_base_path=artifacts_base_path,
        run_id=run_id,
    )
    execution_engine = get_execution_engine(config, broker_client=broker_client)
    monitoring_observer = _build_monitoring_observer(config)
    coordinator = Coordinator(
        feature_engine=FeatureEngine(config),
        strategy=StrategyRouter(config),
        ai_agent=AIAgent(
            config=config,
            model_client=model_client or _build_model_client(config),
        ),
        risk_manager=RiskManager(config),
        execution_engine=execution_engine,
        artifact_manager=lifecycle.artifact_manager,
        monitoring_observer=monitoring_observer,
    )
    notification_handler = _build_notification_handler(
        telegram_config=telegram_config,
        bot_client=telegram_bot_client,
    )
    return ApplicationRuntime(
        mode=config.execution.mode,
        config=config,
        telegram_config=telegram_config,
        lifecycle=lifecycle,
        coordinator=coordinator,
        execution_engine=execution_engine,
        monitoring_observer=monitoring_observer,
        notification_handler=notification_handler,
        health_checker=HealthChecker(),
    )


def _build_model_client(config: AppConfig) -> BaseModelClient:
    del config
    return MockModelClient(
        {
            "action": "REJECT",
            "confidence": 0.0,
            "reasoning": "No external AI provider configured",
            "reject_reason": "no_model_configured",
        }
    )


def _build_monitoring_observer(config: AppConfig) -> MonitoringObserver | None:
    if not config.monitoring.enabled:
        return None
    return MonitoringObserver(
        metrics=MetricsCollector(),
        traces=TraceStore(max_size=config.monitoring.trace_history_size),
        metrics_enabled=config.monitoring.collect_metrics,
        traces_enabled=config.monitoring.collect_traces,
    )


def _build_notification_handler(
    *,
    telegram_config: TelegramConfig,
    bot_client: TelegramBotClient | None,
) -> NotificationEventsHandler | None:
    settings = telegram_config.telegram
    if not settings.enabled:
        return None
    if bot_client is None:
        if not settings.bot_token or not settings.chat_id:
            return None
        bot_client = HTTPTelegramBotClient(bot_token=settings.bot_token)
    notifier = TelegramNotifier(config=settings, bot_client=bot_client)
    return NotificationEventsHandler(config=settings, notifier=notifier)
