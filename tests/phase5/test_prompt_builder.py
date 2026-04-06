from __future__ import annotations

from datetime import datetime, timezone

from app.ai.context_builder import build_ai_context
from app.ai.prompt_builder import build_prompt_payload
from app.domain.enums import SignalDirection
from app.domain.market import MarketState
from app.domain.risk import Portfolio
from app.domain.signal import Signal


def test_prompt_builder_is_deterministic_and_structured() -> None:
    signal = Signal(
        symbol="ETHUSDT",
        timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc),
        direction=SignalDirection.LONG,
        strength=0.8,
        entry_price=100,
        stop_loss=95,
        take_profit=115,
        metadata={},
        setup_tags=["tag1"],
    )
    market = MarketState(
        timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc),
        symbol="ETHUSDT",
        timeframe="15m",
        open=100,
        high=101,
        low=99,
        close=100.5,
        volume=1000,
    )
    context = build_ai_context(signal=signal, market=market, portfolio=Portfolio(balance=1000, equity=1000, open_positions=[], max_drawdown=0))
    first = build_prompt_payload(context)
    second = build_prompt_payload(context)
    assert first == second
    assert first["response_schema"]["allowed_actions"] == ["APPROVE", "ADJUST", "REJECT"]
