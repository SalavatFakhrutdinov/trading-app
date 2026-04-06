from __future__ import annotations

from datetime import datetime, timezone

from app.ai.agent import AIAgent
from app.ai.memory import AIMemory
from app.ai.model_client import FailingModelClient, MockModelClient
from app.core.config import load_app_config
from app.domain.decision import AIDecision
from app.domain.enums import AIAction, SignalDirection
from app.domain.market import MarketState
from app.domain.risk import Portfolio
from app.domain.signal import Signal


def _signal(direction: SignalDirection = SignalDirection.LONG) -> Signal:
    entry_price = 100
    stop_loss = 95
    take_profit = 115
    if direction is SignalDirection.FLAT:
        stop_loss = entry_price
        take_profit = entry_price
    return Signal(
        symbol="ETHUSDT",
        timestamp=datetime.now(timezone.utc),
        direction=direction,
        strength=0.8,
        entry_price=entry_price,
        stop_loss=stop_loss,
        take_profit=take_profit,
        metadata={},
        setup_tags=["breakout"],
    )


def _market() -> MarketState:
    return MarketState(
        timestamp=datetime.now(timezone.utc),
        symbol="ETHUSDT",
        timeframe="15m",
        open=100,
        high=101,
        low=99,
        close=100.5,
        volume=1000,
    )


async def test_agent_happy_path_and_safe_failures() -> None:
    config = load_app_config("configs/config.yaml")
    portfolio = Portfolio(balance=1000, equity=1000, open_positions=[], max_drawdown=0)

    happy = AIAgent(
        config=config,
        model_client=MockModelClient({"action": "APPROVE", "confidence": 0.9, "reasoning": "Aligned"}),
        memory=AIMemory(size=config.ai.memory_size),
    )
    happy._memory.add_decision(AIDecision(action=AIAction.REJECT, confidence=0.1, reasoning="prev", reject_reason="prev_reject"))
    decision = await happy.decide(_signal(), _market(), portfolio)
    assert decision.action in {AIAction.APPROVE, AIAction.ADJUST}

    low_conf = AIAgent(
        config=config,
        model_client=MockModelClient({"action": "APPROVE", "confidence": 0.2, "reasoning": "Weak"}),
    )
    low_conf_decision = await low_conf.decide(_signal(), _market(), portfolio)
    assert low_conf_decision.action is AIAction.REJECT

    failing = AIAgent(config=config, model_client=FailingModelClient())
    failing_decision = await failing.decide(_signal(), _market(), portfolio)
    assert failing_decision.reject_reason == "model_failure"

    flat = await happy.decide(_signal(SignalDirection.FLAT), _market(), portfolio)
    assert flat.reject_reason == "flat_signal"
