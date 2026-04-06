"""Thin notification event bridge.

This module is a config-aware dispatch layer only. It routes already-produced
structured outputs into notifier calls and honors notification toggles.

It is not:
- an orchestration layer
- a decision layer
- a business-rules layer
"""

from __future__ import annotations

from app.core.config import TelegramSettings
from app.domain.decision import AIDecision
from app.domain.market import MarketState
from app.domain.trade import Trade
from app.execution.execution_engine import ExecutionResult
from app.monitoring.healthcheck import HealthCheckResult
from app.notifications.telegram.notifier import NotificationResult, TelegramNotifier
from app.orchestrator.pipeline import PipelineResult
from app.risk.risk_manager import RiskDecision


class NotificationEventsHandler:
    """Config-aware notification router only."""

    def __init__(self, *, config: TelegramSettings, notifier: TelegramNotifier) -> None:
        self._config = config
        self._notifier = notifier

    async def on_signal_detected(self, signal, *, market: MarketState | None = None, rr: float | None = None) -> NotificationResult | None:
        """Dispatch a prepared signal notification if enabled."""

        if not self._config.notifications.signal_detected:
            return None
        return await self._notifier.notify_signal(signal, market=market, rr=rr)

    async def on_ai_decision(self, decision: AIDecision) -> NotificationResult | None:
        """Dispatch a prepared AI decision notification if enabled."""

        if not self._config.notifications.ai_decision:
            return None
        return await self._notifier.notify_ai_decision(decision)

    async def on_trade_opened(
        self,
        execution_result: ExecutionResult,
        *,
        risk_result: RiskDecision | None = None,
        market: MarketState | None = None,
    ) -> NotificationResult | None:
        """Dispatch a prepared trade-opened notification if enabled."""

        if not self._config.notifications.trade_opened:
            return None
        return await self._notifier.notify_trade_opened(execution_result, risk_result=risk_result, market=market)

    async def on_trade_closed(self, trade: Trade) -> NotificationResult | None:
        """Dispatch a prepared trade-closed notification if enabled."""

        if not self._config.notifications.trade_closed:
            return None
        return await self._notifier.notify_trade_closed(trade)

    async def on_health_summary(self, result: HealthCheckResult) -> NotificationResult | None:
        """Dispatch a prepared health-summary notification if enabled."""

        if not self._config.notifications.health_summary:
            return None
        return await self._notifier.notify_health_summary(result)

    async def on_pipeline_result(self, result: PipelineResult, *, market: MarketState | None = None) -> list[NotificationResult]:
        """Route a finished pipeline result into notification calls only.

        This method performs no scoring, filtering, or orchestration branching
        beyond config-aware dispatch.
        """

        responses: list[NotificationResult] = []
        if result.signal is not None:
            rr = None
            if result.risk_result is not None and result.risk_result.rr_validation is not None:
                rr = result.risk_result.rr_validation.raw_rr
            signal_response = await self.on_signal_detected(result.signal, market=market, rr=rr)
            if signal_response is not None:
                responses.append(signal_response)
        if result.ai_decision is not None:
            ai_response = await self.on_ai_decision(result.ai_decision)
            if ai_response is not None:
                responses.append(ai_response)
        if result.execution_result is not None:
            open_response = await self.on_trade_opened(
                result.execution_result,
                risk_result=result.risk_result,
                market=market,
            )
            if open_response is not None:
                responses.append(open_response)
        if result.trade is not None:
            close_response = await self.on_trade_closed(result.trade)
            if close_response is not None:
                responses.append(close_response)
        return responses
