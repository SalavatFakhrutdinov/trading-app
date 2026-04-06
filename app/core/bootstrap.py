"""Thin runtime bootstrap wiring.

This module centralizes dependency composition so scripts remain thin entrypoints.
It wires existing layers together and does not add business logic.
"""

from __future__ import annotations

import asyncio
import signal
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Protocol

from app.ai.agent import AIAgent
from app.ai.model_client import BaseModelClient, MockModelClient
from app.core.config import AppConfig, TelegramConfig, load_app_config, load_telegram_config
from app.core.logger import configure_logging, get_logger
from app.execution.execution_engine import BaseExecutionEngine, get_execution_engine
from app.features.indicators import FeatureEngine
from app.monitoring.healthcheck import HealthChecker, HealthCheckResult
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


class RuntimeState(str, Enum):
    """Service lifecycle states exposed for health and container readiness."""

    STARTING = "starting"
    RUNNING = "running"
    STOPPING = "stopping"
    STOPPED = "stopped"
    FAILED = "failed"


class RuntimeService(Protocol):
    """Long-lived task supervised by the application runtime."""

    name: str

    async def run(self, shutdown_event: asyncio.Event) -> None: ...


class RuntimeIdleService:
    """Default service loop.

    The current runtime does not yet wire market-feed ingestion into the final
    process surface, so the application still needs a supervised long-lived task
    that owns the serve phase and responds to shutdown/failure semantics.
    """

    name = "runtime-idle-service"

    async def run(self, shutdown_event: asyncio.Event) -> None:
        await shutdown_event.wait()


@dataclass(slots=True)
class ApplicationRuntime:
    """Ready-to-run application graph for scripts and packaging layers.

    The runtime explicitly separates:
    - dependency construction
    - component startup
    - long-lived serving
    - graceful shutdown

    It supervises runtime-owned service tasks, but it does not absorb business
    logic from strategy, AI, risk, execution, or orchestrator layers.
    """

    mode: str
    config: AppConfig
    telegram_config: TelegramConfig
    lifecycle: OrchestratorLifecycle
    coordinator: Coordinator
    execution_engine: BaseExecutionEngine
    monitoring_observer: MonitoringObserver | None
    notification_handler: NotificationEventsHandler | None
    health_checker: HealthChecker
    services: tuple[RuntimeService, ...] = field(default_factory=lambda: (RuntimeIdleService(),))
    _shutdown_event: asyncio.Event = field(init=False, repr=False)
    _service_tasks: dict[str, asyncio.Task[None]] = field(
        init=False, repr=False, default_factory=dict
    )
    _fatal_error: BaseException | None = field(init=False, repr=False, default=None)
    _state: RuntimeState = field(init=False, repr=False, default=RuntimeState.STOPPED)
    _started: bool = field(init=False, repr=False, default=False)
    _signal_handlers_installed: bool = field(init=False, repr=False, default=False)
    _signal_exit_code: int = field(init=False, repr=False, default=0)
    _logger_name: str = field(init=False, repr=False, default="app.runtime")

    def __post_init__(self) -> None:
        self._shutdown_event = asyncio.Event()

    @property
    def state(self) -> RuntimeState:
        return self._state

    def register_service(self, service: RuntimeService) -> None:
        """Register an additional long-lived runtime service before startup."""

        if self._state is not RuntimeState.STOPPED:
            raise RuntimeError("Runtime services can only be registered before startup")
        if any(existing.name == service.name for existing in self.services):
            raise ValueError(f"Runtime service already registered: {service.name}")
        self.services = (*self.services, service)

    def request_shutdown(self, *, reason: str, exit_code: int = 0) -> None:
        """Ask the service loop to stop without bypassing graceful shutdown."""

        if self._shutdown_event.is_set():
            return
        self._signal_exit_code = exit_code
        get_logger(self._logger_name).info(
            "shutdown requested",
            extra={"reason": reason, "mode": self.mode},
        )
        self._shutdown_event.set()

    def get_health(self) -> HealthCheckResult:
        """Report runtime health including current service state."""

        return self.health_checker.report(
            config_loaded=self.config is not None,
            orchestrator_initialized=self.coordinator is not None,
            artifact_manager_initialized=self.lifecycle.artifact_manager is not None,
            execution_engine_initialized=self.execution_engine is not None,
            runtime_state=self._state.value,
        )

    async def start(self) -> None:
        """Start lifecycle-managed components and launch supervised services."""

        if self._state is RuntimeState.RUNNING:
            return
        if self._state is RuntimeState.STOPPING:
            raise RuntimeError("Runtime is stopping")
        if self._state is RuntimeState.FAILED:
            raise RuntimeError("Runtime failed; rebuild before restarting")

        logger = get_logger(self._logger_name)
        logger.info("service starting", extra={"mode": self.mode})
        self._state = RuntimeState.STARTING
        self._shutdown_event = asyncio.Event()
        self._fatal_error = None
        self._signal_exit_code = 0
        self._service_tasks.clear()

        try:
            await self.lifecycle.start()
            self._started = True
            for service in self.services:
                self._service_tasks[service.name] = asyncio.create_task(
                    self._run_service(service),
                    name=f"runtime:{service.name}",
                )
            self._state = RuntimeState.RUNNING
            logger.info(
                "service running",
                extra={
                    "mode": self.mode,
                    "run_id": self.lifecycle.run_context.run_id,
                    "services": list(self._service_tasks),
                },
            )
        except Exception:
            self._state = RuntimeState.FAILED
            logger.exception("service failed during startup", extra={"mode": self.mode})
            await self._stop_lifecycle()
            raise

    async def serve(self) -> None:
        """Block in the serving phase until shutdown or a fatal task failure."""

        if self._state is RuntimeState.STOPPED:
            await self.start()
        if self._state is not RuntimeState.RUNNING:
            raise RuntimeError(f"Runtime cannot serve while state={self._state.value}")

        self._install_signal_handlers()
        await self._shutdown_event.wait()
        if self._fatal_error is not None:
            raise RuntimeError("Critical runtime service failed") from self._fatal_error

    async def run_forever(self) -> int:
        """Run the service until signal-driven shutdown or fatal failure."""

        logger = get_logger(self._logger_name)
        logger.info(
            "runtime built",
            extra={"mode": self.mode, "run_id": self.lifecycle.run_context.run_id},
        )
        exit_code = 0
        try:
            await self.start()
            await self.serve()
        except Exception:
            exit_code = 1
            logger.exception("fatal runtime failure", extra={"mode": self.mode})
        finally:
            try:
                await self.stop()
            except Exception:
                exit_code = 1
                logger.exception("runtime shutdown failed", extra={"mode": self.mode})
        return exit_code if exit_code != 0 else self._signal_exit_code

    async def stop(self) -> None:
        """Gracefully stop service tasks and lifecycle-managed components."""

        if self._state is RuntimeState.STOPPED:
            return

        logger = get_logger(self._logger_name)
        if self._state is not RuntimeState.FAILED:
            self._state = RuntimeState.STOPPING
        logger.info("service stopping", extra={"mode": self.mode})
        self.request_shutdown(reason="runtime_stop")
        self._remove_signal_handlers()
        await self._stop_services()
        await self._stop_lifecycle()
        self._state = RuntimeState.FAILED if self._fatal_error is not None else RuntimeState.STOPPED
        logger.info("service stopped", extra={"mode": self.mode, "state": self._state.value})

    async def _run_service(self, service: RuntimeService) -> None:
        try:
            await service.run(self._shutdown_event)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            if self._fatal_error is None:
                self._fatal_error = exc
                self._state = RuntimeState.FAILED
                self._signal_exit_code = 1
                get_logger(self._logger_name).exception(
                    "runtime service task failed",
                    extra={"service": service.name, "mode": self.mode},
                )
                self._shutdown_event.set()
            raise

    async def _stop_services(self) -> None:
        if not self._service_tasks:
            return
        tasks = list(self._service_tasks.values())
        done, pending = await asyncio.wait(tasks, timeout=1.0)
        del done
        for task in pending:
            task.cancel()
        if pending:
            await asyncio.gather(*pending, return_exceptions=True)
        self._service_tasks.clear()

    async def _stop_lifecycle(self) -> None:
        if not self._started:
            return
        await self.lifecycle.stop()
        self._started = False

    def _install_signal_handlers(self) -> None:
        if self._signal_handlers_installed:
            return
        loop = asyncio.get_running_loop()
        for sig, exit_code in ((signal.SIGTERM, 0), (signal.SIGINT, 130)):
            try:
                loop.add_signal_handler(
                    sig,
                    lambda handled_sig=sig, handled_exit=exit_code: self.request_shutdown(
                        reason=f"signal:{handled_sig.name.lower()}",
                        exit_code=handled_exit,
                    ),
                )
            except NotImplementedError:
                continue
        self._signal_handlers_installed = True

    def _remove_signal_handlers(self) -> None:
        if not self._signal_handlers_installed:
            return
        loop = asyncio.get_running_loop()
        for sig in (signal.SIGTERM, signal.SIGINT):
            try:
                loop.remove_signal_handler(sig)
            except NotImplementedError:
                continue
        self._signal_handlers_installed = False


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
    configure_logging(config.logging.level)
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
