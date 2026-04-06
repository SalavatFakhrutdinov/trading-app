from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from app.domain.decision import AIDecision
from app.domain.enums import AIAction, PositionSide, RetestType, ScenarioType, SignalDirection, Trend
from app.domain.market import LevelContext, MarketState, ScenarioContext
from app.domain.signal import Signal
from app.domain.trade import Trade


def test_valid_market_state() -> None:
    market_state = MarketState(
        timestamp=datetime.now(timezone.utc),
        symbol="BTCUSDT",
        timeframe="15m",
        open=100.0,
        high=110.0,
        low=95.0,
        close=108.0,
        volume=1200.0,
        bid=107.5,
        ask=108.5,
        indicators={"atr": 2.4},
        features={"momentum": 0.8},
        trend=Trend.BULLISH,
        volume_profile={"poc": 105.0},
        orderflow={"delta": 250.0},
    )

    assert market_state.symbol == "BTCUSDT"
    assert market_state.trend is Trend.BULLISH


def test_valid_signal() -> None:
    signal = Signal(
        symbol="BTCUSDT",
        timestamp=datetime.now(timezone.utc),
        direction=SignalDirection.LONG,
        strength=0.82,
        entry_price=100.0,
        stop_loss=95.0,
        take_profit=115.0,
        metadata={"pattern": "retest"},
        level_context=LevelContext(
            level_price=99.5,
            timeframe="4h",
            level_type="support",
            strength_score=0.9,
            retest_type=RetestType.RETEST,
            is_extremum_level=True,
        ),
        scenario_context=ScenarioContext(
            scenario=ScenarioType.TREND_CONTINUATION,
            impulse_confirmed=True,
            accumulation_confirmed=False,
            room_to_target_pct=4.5,
            local_trend_aligned=True,
            global_trend_aligned=True,
        ),
        setup_tags=["breakout", "trend"],
    )

    assert signal.direction is SignalDirection.LONG
    assert signal.level_context is not None


def test_valid_ai_decision() -> None:
    decision = AIDecision(
        action=AIAction.ADJUST,
        confidence=0.91,
        adjusted_entry=100.5,
        adjusted_sl=95.5,
        adjusted_tp=116.0,
        reasoning="Tighter entry improves reward-to-risk while trend remains aligned.",
        setup_score=0.88,
    )

    assert decision.action is AIAction.ADJUST
    assert decision.adjusted_entry == 100.5


def test_nested_trade_validation() -> None:
    now = datetime.now(timezone.utc)
    signal = Signal(
        symbol="BTCUSDT",
        timestamp=now,
        direction=SignalDirection.LONG,
        strength=0.8,
        entry_price=100.0,
        stop_loss=95.0,
        take_profit=115.0,
        metadata={},
        setup_tags=["phase1"],
    )
    decision = AIDecision(
        action=AIAction.APPROVE,
        confidence=0.9,
        reasoning="Setup meets filters.",
    )
    market = MarketState(
        timestamp=now,
        symbol="BTCUSDT",
        timeframe="15m",
        open=100.0,
        high=110.0,
        low=95.0,
        close=109.0,
        volume=1000.0,
    )

    trade = Trade(
        symbol="BTCUSDT",
        entry_price=100.0,
        exit_price=112.0,
        quantity=0.5,
        side=PositionSide.LONG,
        pnl=6.0,
        pnl_percent=12.0,
        opened_at=now,
        closed_at=now + timedelta(hours=2),
        signal=signal,
        ai_decision=decision,
        market_snapshot=market,
    )

    assert trade.signal.symbol == "BTCUSDT"
    assert trade.ai_decision.action is AIAction.APPROVE


@pytest.mark.parametrize(
    ("payload", "error_message"),
    [
        (
            {
                "action": AIAction.REJECT,
                "confidence": 0.4,
                "reasoning": "Fails filters.",
            },
            "reject_reason is required when action is reject",
        ),
        (
            {
                "action": AIAction.REJECT,
                "confidence": 0.4,
                "reasoning": "Fails filters.",
                "reject_reason": "Low room to target.",
                "adjusted_entry": 100.5,
            },
            "reject decisions cannot include adjusted price levels",
        ),
        (
            {
                "action": AIAction.ADJUST,
                "confidence": 0.75,
                "reasoning": "Entry should be tighter.",
            },
            "adjust decisions must include at least one adjusted price level",
        ),
        (
            {
                "action": AIAction.APPROVE,
                "confidence": 0.9,
                "reasoning": "Setup meets filters.",
                "adjusted_tp": 115.0,
            },
            "approve decisions cannot include adjusted price levels",
        ),
        (
            {
                "action": AIAction.APPROVE,
                "confidence": 0.9,
                "reasoning": "Setup meets filters.",
                "reject_reason": "Not applicable.",
            },
            "reject_reason is only allowed when action is reject",
        ),
    ],
)
def test_ai_decision_rejects_inconsistent_action_payloads(
    payload: dict[str, object],
    error_message: str,
) -> None:
    with pytest.raises(ValueError, match=error_message):
        AIDecision(**payload)
