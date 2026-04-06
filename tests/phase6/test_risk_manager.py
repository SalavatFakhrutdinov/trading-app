from __future__ import annotations

from datetime import datetime, timezone

from app.core.config import load_app_config
from app.domain.decision import AIDecision
from app.domain.enums import AIAction, PositionSide, SignalDirection
from app.domain.market import MarketState
from app.domain.order import Position
from app.domain.risk import Portfolio
from app.domain.signal import Signal
from app.risk.risk_manager import RiskManager


def _signal(direction: SignalDirection = SignalDirection.LONG) -> Signal:
    entry = 100.0
    stop = 95.0
    take_profit = 115.0
    if direction is SignalDirection.FLAT:
        stop = entry
        take_profit = entry
    return Signal(
        symbol="ETHUSDT",
        timestamp=datetime.now(timezone.utc),
        direction=direction,
        strength=0.8,
        entry_price=entry,
        stop_loss=stop,
        take_profit=take_profit,
        metadata={},
        setup_tags=[],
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


def test_risk_manager_enforces_ai_flat_positions_rr_and_valid_setup() -> None:
    config = load_app_config("configs/config.yaml")
    manager = RiskManager(config)
    market = _market()
    portfolio = Portfolio(balance=10_000, equity=10_000, open_positions=[], max_drawdown=0)

    ai_reject = manager.assess(
        signal=_signal(),
        ai_decision=AIDecision(action=AIAction.REJECT, confidence=0.1, reasoning="no", reject_reason="weak"),
        portfolio=portfolio,
        market=market,
    )
    flat = manager.assess(
        signal=_signal(SignalDirection.FLAT),
        ai_decision=AIDecision(action=AIAction.APPROVE, confidence=0.9, reasoning="ok"),
        portfolio=portfolio,
        market=market,
    )
    full_portfolio = Portfolio(
        balance=10_000,
        equity=10_000,
        max_drawdown=0,
        open_positions=[
            Position(symbol="A", side=PositionSide.LONG, entry_price=1, quantity=1, opened_at=datetime.now(timezone.utc)),
            Position(symbol="B", side=PositionSide.LONG, entry_price=1, quantity=1, opened_at=datetime.now(timezone.utc)),
            Position(symbol="C", side=PositionSide.LONG, entry_price=1, quantity=1, opened_at=datetime.now(timezone.utc)),
        ],
    )
    max_positions = manager.assess(
        signal=_signal(),
        ai_decision=AIDecision(action=AIAction.APPROVE, confidence=0.9, reasoning="ok"),
        portfolio=full_portfolio,
        market=market,
    )
    low_rr_signal = Signal(
        symbol="ETHUSDT",
        timestamp=datetime.now(timezone.utc),
        direction=SignalDirection.LONG,
        strength=0.8,
        entry_price=100,
        stop_loss=99,
        take_profit=101,
        metadata={},
        setup_tags=[],
    )
    low_rr = manager.assess(
        signal=low_rr_signal,
        ai_decision=AIDecision(action=AIAction.APPROVE, confidence=0.9, reasoning="ok"),
        portfolio=portfolio,
        market=market,
    )
    valid = manager.assess(
        signal=_signal(),
        ai_decision=AIDecision(action=AIAction.ADJUST, confidence=0.95, adjusted_entry=100, adjusted_sl=95, adjusted_tp=115, reasoning="tight"),
        portfolio=portfolio,
        market=market,
    )

    assert ai_reject.approved is False and ai_reject.rejection_reason == "weak"
    assert flat.approved is False and flat.rejection_reason == "flat_signal"
    assert max_positions.approved is False and max_positions.rejection_reason == "max_open_positions_reached"
    assert low_rr.approved is False and low_rr.rejection_reason == "rr_below_minimum"
    assert valid.approved is True
    assert valid.quantity is not None and valid.quantity > 0
