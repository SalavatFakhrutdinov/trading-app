from __future__ import annotations

from datetime import datetime, timezone

from app.core.config import load_telegram_config
from app.domain.decision import AIDecision
from app.domain.enums import AIAction, OrderSide, OrderType, SignalDirection
from app.domain.market import MarketState
from app.domain.order import Order
from app.domain.signal import Signal
from app.execution.execution_engine import ExecutionResult
from app.notifications.events_handler import NotificationEventsHandler
from app.notifications.telegram.bot import FakeTelegramBotClient
from app.notifications.telegram.notifier import TelegramNotifier
from app.orchestrator.pipeline import PipelineResult
from app.risk.risk_manager import RiskDecision


async def test_phase12_notification_flow_consumes_pipeline_results_passively() -> None:
    settings = load_telegram_config("configs/telegram.yaml").telegram.model_copy(update={"chat_id": "1"})
    bot = FakeTelegramBotClient()
    handler = NotificationEventsHandler(
        config=settings,
        notifier=TelegramNotifier(config=settings, bot_client=bot),
    )
    market = MarketState(
        timestamp=datetime.now(timezone.utc),
        symbol="ETHUSDT",
        timeframe="15m",
        open=100,
        high=101,
        low=99,
        close=100,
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
        setup_tags=["breakout"],
    )
    ai = AIDecision(action=AIAction.APPROVE, confidence=0.9, reasoning="ok")
    risk = RiskDecision(
        approved=True,
        rejection_reason=None,
        signal=signal,
        ai_decision=ai,
        quantity=1,
        adjusted_entry=100,
        adjusted_sl=95,
        adjusted_tp=115,
    )
    order = Order(symbol="ETHUSDT", side=OrderSide.BUY, type=OrderType.MARKET, quantity=1, timestamp=market.timestamp)
    execution = ExecutionResult(True, "filled", 1, 100.1, "paper", order)
    result = PipelineResult(signal=signal, ai_decision=ai, risk_result=risk, execution_result=execution)

    responses = await handler.on_pipeline_result(result, market=market)
    assert len(responses) >= 3
    assert all(response.channel == "telegram" for response in responses)
    sent_types = [message["type"] for message in bot.sent_messages]
    assert "photo" in sent_types or "text" in sent_types
    assert len(sent_types) == len(responses)
