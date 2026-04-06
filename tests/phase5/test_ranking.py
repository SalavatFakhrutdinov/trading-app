from __future__ import annotations

from datetime import datetime, timezone

from app.ai.context_builder import build_ai_context
from app.ai.ranking import rank_decision
from app.domain.decision import AIDecision
from app.domain.enums import AIAction, ScenarioType, SignalDirection
from app.domain.market import MarketState, ScenarioContext
from app.domain.risk import Portfolio
from app.domain.signal import Signal


def _context(local_aligned: bool = True, global_aligned: bool = True, room: float = 3.0):
    signal = Signal(
        symbol="ETHUSDT",
        timestamp=datetime.now(timezone.utc),
        direction=SignalDirection.LONG,
        strength=0.9,
        entry_price=100,
        stop_loss=95,
        take_profit=115,
        metadata={},
        scenario_context=ScenarioContext(
            scenario=ScenarioType.BREAKOUT,
            impulse_confirmed=True,
            accumulation_confirmed=False,
            room_to_target_pct=room,
            local_trend_aligned=local_aligned,
            global_trend_aligned=global_aligned,
        ),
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
        orderflow={"imbalance": 0.2},
    )
    return build_ai_context(signal=signal, market=market, portfolio=Portfolio(balance=1000, equity=1000, open_positions=[], max_drawdown=0))


def test_ranking_passes_high_confidence_and_downgrades_weak_context() -> None:
    decision = AIDecision(action=AIAction.APPROVE, confidence=0.9, reasoning="good")
    passed = rank_decision(decision, context=_context(), confidence_threshold=0.6)
    weak = rank_decision(decision, context=_context(local_aligned=False), confidence_threshold=0.6)
    assert passed.status == "pass"
    assert passed.score_adjustment == 0.0
    assert weak.status == "hold"
    assert weak.score_adjustment < 0
