from __future__ import annotations

from datetime import datetime, timezone
import importlib

from app.core.config import load_app_config
from app.domain.decision import AIDecision
from app.domain.enums import AIAction, OrderType, SignalDirection
from app.domain.market import MarketState
from app.domain.risk import Portfolio
from app.domain.signal import Signal
from app.execution.execution_engine import ExecutionResult, build_order_from_risk_decision, get_execution_engine
from app.risk.risk_manager import RiskManager


def _signal() -> Signal:
    return Signal(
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


def test_execution_engine_common_contract_and_order_builder() -> None:
    execution_engine_module = importlib.import_module("app.execution.execution_engine")
    config = load_app_config("configs/config.yaml")
    engine = get_execution_engine(config)
    assert engine is not None

    risk = RiskManager(config).assess(
        signal=_signal(),
        ai_decision=AIDecision(action=AIAction.APPROVE, confidence=0.9, reasoning="ok"),
        portfolio=Portfolio(balance=10_000, equity=10_000, open_positions=[], max_drawdown=0),
        market=MarketState(
            timestamp=datetime.now(timezone.utc),
            symbol="ETHUSDT",
            timeframe="15m",
            open=100,
            high=101,
            low=99,
            close=100.5,
            volume=1000,
        ),
    )
    order = build_order_from_risk_decision(risk, order_type=OrderType.MARKET)
    assert order.quantity > 0
    sample = ExecutionResult(
        accepted=True,
        status="filled",
        filled_quantity=order.quantity,
        avg_fill_price=100.0,
        execution_mode="paper",
        order=order,
    )
    assert sample.accepted is True
    assert not hasattr(execution_engine_module, "ExecutionRequest")
