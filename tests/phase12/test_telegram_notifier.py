from __future__ import annotations

from datetime import datetime, timezone

from app.core.config import load_telegram_config
from app.domain.decision import AIDecision
from app.domain.enums import AIAction, SignalDirection
from app.domain.market import MarketState
from app.domain.signal import Signal
from app.notifications.telegram.bot import FakeTelegramBotClient
from app.notifications.telegram.image_renderer import ImageRenderer
from app.notifications.telegram.notifier import TelegramNotifier


class _FailingBot(FakeTelegramBotClient):
    async def send_text(self, *, chat_id: str, text: str):
        raise RuntimeError("send failed")


class _FailingRenderer(ImageRenderer):
    def render_signal_chart(self, *, market, signal=None):
        raise RuntimeError("render failed")


async def test_telegram_notifier_sends_text_or_photo_and_handles_failures() -> None:
    cfg = load_telegram_config("configs/telegram.yaml").telegram.model_copy(update={"chat_id": "1"})
    bot = FakeTelegramBotClient()
    notifier = TelegramNotifier(config=cfg, bot_client=bot, image_renderer=ImageRenderer())
    market = MarketState(
        timestamp=datetime.now(timezone.utc),
        symbol="ETHUSDT",
        timeframe="15m",
        open=100,
        high=110,
        low=90,
        close=105,
        volume=1000,
    )
    signal = Signal(
        symbol="ETHUSDT",
        timestamp=market.timestamp,
        direction=SignalDirection.LONG,
        strength=0.8,
        entry_price=100,
        stop_loss=95,
        take_profit=115,
        metadata={},
        setup_tags=[],
    )
    ok = await notifier.notify_signal(signal, market=market)
    assert ok.sent is True
    assert ok.message_type == "signal"

    fail_notifier = TelegramNotifier(config=cfg.model_copy(update={"include_chart": False}), bot_client=_FailingBot())
    failed = await fail_notifier.notify_ai_decision(AIDecision(action=AIAction.APPROVE, confidence=0.9, reasoning="ok"))
    assert failed.sent is False
    assert failed.error is not None

    fallback_notifier = TelegramNotifier(
        config=cfg.model_copy(update={"include_chart": True}),
        bot_client=FakeTelegramBotClient(),
        image_renderer=_FailingRenderer(),
    )
    fallback = await fallback_notifier.notify_signal(signal, market=market)
    assert fallback.sent is True
