from __future__ import annotations

from datetime import datetime, timezone

from app.ai.context_builder import build_ai_context
from app.domain.decision import AIDecision
from app.domain.enums import AIAction, LevelType, ScenarioType, SignalDirection
from app.domain.market import LevelContext, MarketState, ScenarioContext
from app.domain.risk import Portfolio
from app.domain.signal import Signal
from app.domain.trade import Trade


def _signal() -> Signal:
    return Signal(
        symbol="ETHUSDT",
        timestamp=datetime.now(timezone.utc),
        direction=SignalDirection.LONG,
        strength=0.8,
        entry_price=100,
        stop_loss=95,
        take_profit=115,
        metadata={"btc_regime": "bullish"},
        level_context=LevelContext(level_price=100, timeframe="D1", level_type=LevelType.SUPPORT, strength_score=0.8),
        scenario_context=ScenarioContext(
            scenario=ScenarioType.BREAKOUT,
            impulse_confirmed=True,
            accumulation_confirmed=False,
            room_to_target_pct=4.0,
            local_trend_aligned=True,
            global_trend_aligned=True,
        ),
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
        bid=100.4,
        ask=100.6,
        orderflow={"imbalance": 0.2, "delta": 50.0},
    )


def test_context_builder_builds_structured_context_and_handles_optionals() -> None:
    signal = _signal()
    market = _market()
    portfolio = Portfolio(balance=1000, equity=1000, open_positions=[], max_drawdown=0)
    trade = Trade(
        symbol="ETHUSDT",
        entry_price=100,
        exit_price=105,
        quantity=1,
        side="long",
        pnl=5,
        pnl_percent=5,
        opened_at=datetime.now(timezone.utc),
        closed_at=datetime.now(timezone.utc),
        signal=signal,
        ai_decision=AIDecision(action=AIAction.APPROVE, confidence=0.9, reasoning="ok"),
        market_snapshot=market,
    )
    context = build_ai_context(
        signal=signal,
        market=market,
        portfolio=portfolio,
        recent_trades=[trade],
        recent_decisions=[AIDecision(action=AIAction.REJECT, confidence=0.2, reasoning="no", reject_reason="weak")],
    )
    assert context.signal.symbol == "ETHUSDT"
    assert context.level_context is not None
    assert context.scenario_context is not None
    assert context.orderflow_summary["imbalance"] == 0.2
    assert len(context.recent_trades) == 1
    assert len(context.recent_decisions) == 1
