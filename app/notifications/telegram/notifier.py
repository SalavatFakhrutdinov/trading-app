"""Thin Telegram notification sender."""

from __future__ import annotations

from dataclasses import dataclass

from app.core.config import TelegramSettings
from app.domain.decision import AIDecision
from app.domain.market import MarketState
from app.domain.signal import Signal
from app.domain.trade import Trade
from app.execution.execution_engine import ExecutionResult
from app.monitoring.healthcheck import HealthCheckResult
from app.notifications.telegram.bot import TelegramBotClient, TelegramSendResult
from app.notifications.telegram.formatter import (
    format_ai_decision,
    format_health_summary,
    format_signal,
    format_trade_closed,
    format_trade_opened,
)
from app.notifications.telegram.image_renderer import ImageRenderer
from app.risk.risk_manager import RiskDecision


@dataclass(frozen=True, slots=True)
class NotificationResult:
    sent: bool
    channel: str
    message_type: str
    error: str | None = None


class TelegramNotifier:
    """Notification-only Telegram wrapper.

    Failures are contained in structured results and never alter pipeline
    decisions.
    """

    def __init__(
        self,
        *,
        config: TelegramSettings,
        bot_client: TelegramBotClient,
        image_renderer: ImageRenderer | None = None,
    ) -> None:
        self._config = config
        self._bot = bot_client
        self._image_renderer = image_renderer or ImageRenderer()

    async def notify_signal(
        self,
        signal: Signal,
        *,
        market: MarketState | None = None,
        rr: float | None = None,
    ) -> NotificationResult:
        return await self._send(
            text=format_signal(signal, rr=rr),
            market=market,
            signal=signal,
            message_type="signal",
        )

    async def notify_ai_decision(self, decision: AIDecision) -> NotificationResult:
        return await self._send(text=format_ai_decision(decision), message_type="ai_decision")

    async def notify_trade_opened(
        self,
        execution_result: ExecutionResult,
        *,
        risk_result: RiskDecision | None = None,
        market: MarketState | None = None,
    ) -> NotificationResult:
        return await self._send(
            text=format_trade_opened(execution_result, risk_result=risk_result),
            market=market,
            message_type="trade_opened",
        )

    async def notify_trade_closed(self, trade: Trade) -> NotificationResult:
        return await self._send(
            text=format_trade_closed(trade),
            market=trade.market_snapshot,
            signal=trade.signal,
            message_type="trade_closed",
        )

    async def notify_health_summary(self, result: HealthCheckResult) -> NotificationResult:
        return await self._send(text=format_health_summary(result), message_type="health_summary")

    async def _send(
        self,
        *,
        text: str,
        message_type: str,
        market: MarketState | None = None,
        signal: Signal | None = None,
    ) -> NotificationResult:
        if not self._config.enabled:
            return NotificationResult(False, "telegram", message_type, error="telegram_disabled")
        try:
            if self._config.include_chart:
                try:
                    rendered = self._image_renderer.render_signal_chart(market=market, signal=signal)
                except Exception:
                    rendered = None
                if rendered is not None:
                    result = await self._bot.send_photo(
                        chat_id=self._config.chat_id,
                        caption=text,
                        image_bytes=rendered.image_bytes,
                        filename=rendered.filename,
                    )
                    return _map_send_result(result, message_type)

            result = await self._bot.send_text(chat_id=self._config.chat_id, text=text)
            return _map_send_result(result, message_type)
        except Exception as exc:
            return NotificationResult(False, "telegram", message_type, error=str(exc))


def _map_send_result(result: TelegramSendResult, message_type: str) -> NotificationResult:
    return NotificationResult(
        sent=result.sent,
        channel=result.channel,
        message_type=message_type,
        error=result.error,
    )
