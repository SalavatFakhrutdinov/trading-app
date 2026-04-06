from __future__ import annotations

from datetime import datetime, timezone

from app.ai.memory import AIMemory
from app.domain.decision import AIDecision
from app.domain.enums import AIAction, PositionSide, SignalDirection
from app.domain.market import MarketState
from app.domain.signal import Signal
from app.domain.trade import Trade


def _trade(index: int) -> Trade:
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
    market = MarketState(
        timestamp=datetime.now(timezone.utc),
        symbol="ETHUSDT",
        timeframe="15m",
        open=100,
        high=101,
        low=99,
        close=100.5,
        volume=1000,
    )
    return Trade(
        symbol="ETHUSDT",
        entry_price=100,
        exit_price=105,
        quantity=1,
        side=PositionSide.LONG,
        pnl=5,
        pnl_percent=5,
        opened_at=datetime.now(timezone.utc),
        closed_at=datetime.now(timezone.utc),
        signal=signal,
        ai_decision=AIDecision(action=AIAction.APPROVE, confidence=0.9, reasoning="ok"),
        market_snapshot=market,
    )


def test_memory_is_bounded_and_tracks_recent_items() -> None:
    memory = AIMemory(size=2)
    memory.add_trade(_trade(1))
    memory.add_trade(_trade(2))
    memory.add_trade(_trade(3))
    memory.add_decision(AIDecision(action=AIAction.APPROVE, confidence=0.9, reasoning="1"))
    memory.add_decision(AIDecision(action=AIAction.REJECT, confidence=0.1, reasoning="2", reject_reason="x"))
    memory.add_decision(AIDecision(action=AIAction.REJECT, confidence=0.1, reasoning="3", reject_reason="y"))
    assert len(memory.get_recent_trades()) == 2
    assert len(memory.get_recent_decisions()) == 2
