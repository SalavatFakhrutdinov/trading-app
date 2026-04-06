from __future__ import annotations

from datetime import datetime, timezone

from app.core.config import load_telegram_config
from app.domain.decision import AIDecision
from app.domain.enums import AIAction, OrderSide, OrderType, PositionSide, SignalDirection
from app.domain.market import MarketState
from app.domain.order import Order
from app.domain.signal import Signal
from app.domain.trade import Trade
from app.execution.execution_engine import ExecutionResult
from app.notifications.events_handler import NotificationEventsHandler
from app.notifications.telegram.bot import FakeTelegramBotClient
from app.notifications.telegram.notifier import TelegramNotifier


async def test_events_handler_routes_notifications_and_respects_toggles() -> None:
    settings = load_telegram_config("configs/telegram.yaml").telegram.model_copy(update={"chat_id": "1"})
    bot = FakeTelegramBotClient()
    handler = NotificationEventsHandler(
        config=settings,
        notifier=TelegramNotifier(config=settings, bot_client=bot),
    )
    signal = Signal(
        symbol="ETHUSDT",
        timestamp=datetime.now(timezone.utc),
        direction=SignalDirection.LONG,
        strength=0.8,
        entry_price=100,
        stop_loss=95,
        take_profit=115,
        metadata={},
        setup_tags=[],
    )
    ai = AIDecision(action=AIAction.APPROVE, confidence=0.9, reasoning="ok")
    order = Order(symbol="ETHUSDT", side=OrderSide.BUY, type=OrderType.MARKET, quantity=1, timestamp=signal.timestamp)
    execution = ExecutionResult(True, "filled", 1, 100.1, "paper", order)
    market = MarketState(timestamp=signal.timestamp, symbol="ETHUSDT", timeframe="15m", open=100, high=101, low=99, close=100, volume=1000)
    trade = Trade(
        symbol="ETHUSDT",
        entry_price=100,
        exit_price=105,
        quantity=1,
        side=PositionSide.LONG,
        pnl=5,
        pnl_percent=5,
        opened_at=signal.timestamp,
        closed_at=signal.timestamp,
        signal=signal,
        ai_decision=ai,
        market_snapshot=market,
    )

    assert await handler.on_signal_detected(signal, market=market) is not None
    assert await handler.on_ai_decision(ai) is not None
    assert await handler.on_trade_opened(execution, market=market) is not None
    assert await handler.on_trade_closed(trade) is not None

    muted = settings.model_copy(update={"notifications": settings.notifications.model_copy(update={"ai_decision": False})})
    muted_handler = NotificationEventsHandler(
        config=muted,
        notifier=TelegramNotifier(config=muted, bot_client=bot),
    )
    assert await muted_handler.on_ai_decision(ai) is None
    assert not hasattr(handler, "generate_signal")
    assert not hasattr(handler, "assess_risk")
