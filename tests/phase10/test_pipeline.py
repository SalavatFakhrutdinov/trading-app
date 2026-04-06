from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from app.artifacts.artifact_manager import ArtifactManager
from app.artifacts.run_context import RunContext
from app.core.config import load_app_config
from app.domain.decision import AIDecision
from app.domain.enums import AIAction, OrderSide, OrderType, PositionSide, SignalDirection
from app.domain.market import MarketState, OrderflowSnapshot
from app.domain.order import Order, Position
from app.domain.risk import Portfolio
from app.domain.signal import Signal
from app.domain.trade import Trade
from app.execution.execution_engine import ExecutionResult
from app.features.indicators import FeatureSnapshot
from app.orchestrator.pipeline import PipelineInput, TradingPipeline
from app.risk.risk_manager import RiskDecision


def _market(price: float = 100.0) -> MarketState:
    return MarketState(
        timestamp=datetime.now(timezone.utc),
        symbol="ETHUSDT",
        timeframe="15m",
        open=price,
        high=price + 1,
        low=price - 1,
        close=price,
        volume=1000,
        bid=price - 0.1,
        ask=price + 0.1,
    )


def _signal(direction: SignalDirection = SignalDirection.LONG) -> Signal:
    return Signal(
        symbol="ETHUSDT",
        timestamp=datetime.now(timezone.utc),
        direction=direction,
        strength=0.8,
        entry_price=100,
        stop_loss=95 if direction is SignalDirection.LONG else 105 if direction is SignalDirection.SHORT else 100,
        take_profit=115 if direction is SignalDirection.LONG else 90 if direction is SignalDirection.SHORT else 100,
        metadata={},
        setup_tags=[],
    )


@dataclass
class _FeatureEngine:
    called: bool = False

    def compute(self, **kwargs) -> FeatureSnapshot:
        self.called = True
        return FeatureSnapshot(
            indicators={"atr": 1.0},
            market_context={"regime": "normal"},
            orderflow={"delta": 1.0},
            accumulation=None,
            volatility=type("V", (), {"normalized_atr": 0.1, "realized_range_pct": 0.2, "regime": None, "is_contraction": False, "is_expansion": False})(),
            tape=type("T", (), {"large_trade_count": 0, "largest_trade_notional": 0.0, "burst_detected": False})(),
            imbalance=type("I", (), {"imbalance_ratio": 0.0})(),
            liquidity_clusters=None,
        )


@dataclass
class _Strategy:
    signal: Signal

    def generate_signal(self, market, portfolio=None, **kwargs) -> Signal:
        return self.signal


@dataclass
class _AIAgent:
    decision: AIDecision

    async def decide(self, signal, market, portfolio, **kwargs) -> AIDecision:
        return self.decision


@dataclass
class _RiskManager:
    decision: RiskDecision

    def assess(self, **kwargs) -> RiskDecision:
        return self.decision


@dataclass
class _ExecutionEngine:
    result: ExecutionResult

    async def execute(self, order, market=None) -> ExecutionResult:
        return self.result


def _risk_decision(signal: Signal, ai: AIDecision, approved: bool = True) -> RiskDecision:
    return RiskDecision(
        approved=approved,
        rejection_reason=None if approved else "risk_rejected",
        signal=signal,
        ai_decision=ai,
        quantity=1,
        adjusted_entry=signal.entry_price,
        adjusted_sl=signal.stop_loss,
        adjusted_tp=signal.take_profit,
    )


async def test_pipeline_happy_path_and_stop_conditions(tmp_path) -> None:
    config = load_app_config("configs/config.yaml")
    artifact_manager = ArtifactManager(RunContext(base_path=tmp_path, run_id="pipeline-run"), config=config)
    market = _market()
    portfolio = Portfolio(balance=10_000, equity=10_000, open_positions=[], max_drawdown=0)
    signal = _signal()
    ai = AIDecision(action=AIAction.APPROVE, confidence=0.9, reasoning="ok")
    risk = _risk_decision(signal, ai)
    order = Order(symbol="ETHUSDT", side=OrderSide.BUY, type=OrderType.MARKET, quantity=1, stop_loss=95, take_profit=115, timestamp=signal.timestamp)
    execution = ExecutionResult(True, "filled", 1, 100.1, "paper", order)
    pipeline = TradingPipeline(
        feature_engine=_FeatureEngine(),
        strategy=_Strategy(signal),
        ai_agent=_AIAgent(ai),
        risk_manager=_RiskManager(risk),
        execution_engine=_ExecutionEngine(execution),
        artifact_manager=artifact_manager,
    )

    result = await pipeline.run(
        PipelineInput(
            market=market,
            portfolio=portfolio,
            histories={"15m": [market], "D1": [market], "H4": [market], "H1": [market]},
            orderflow_snapshot=OrderflowSnapshot(bid_depth=0, ask_depth=0),
        )
    )
    assert result.stopped is False
    assert result.execution_result is not None

    flat_result = await TradingPipeline(
        feature_engine=_FeatureEngine(),
        strategy=_Strategy(_signal(SignalDirection.FLAT)),
        ai_agent=_AIAgent(ai),
        risk_manager=_RiskManager(risk),
        execution_engine=_ExecutionEngine(execution),
        artifact_manager=artifact_manager,
    ).run(PipelineInput(market=market, portfolio=portfolio, histories={"15m": [market], "D1": [market], "H4": [market], "H1": [market]}))
    assert flat_result.stopped_stage == "strategy"

    rejected_ai = AIDecision(action=AIAction.REJECT, confidence=0.1, reasoning="no", reject_reason="ai")
    ai_result = await TradingPipeline(
        feature_engine=_FeatureEngine(),
        strategy=_Strategy(signal),
        ai_agent=_AIAgent(rejected_ai),
        risk_manager=_RiskManager(risk),
        execution_engine=_ExecutionEngine(execution),
        artifact_manager=artifact_manager,
    ).run(PipelineInput(market=market, portfolio=portfolio, histories={"15m": [market], "D1": [market], "H4": [market], "H1": [market]}))
    assert ai_result.stopped_stage == "ai"

    risk_result = await TradingPipeline(
        feature_engine=_FeatureEngine(),
        strategy=_Strategy(signal),
        ai_agent=_AIAgent(ai),
        risk_manager=_RiskManager(_risk_decision(signal, ai, approved=False)),
        execution_engine=_ExecutionEngine(execution),
        artifact_manager=artifact_manager,
    ).run(PipelineInput(market=market, portfolio=portfolio, histories={"15m": [market], "D1": [market], "H4": [market], "H1": [market]}))
    assert risk_result.stopped_stage == "risk"

    exec_rejected = ExecutionResult(False, "rejected", 0, None, "paper", order, rejection_reason="venue")
    exec_result = await TradingPipeline(
        feature_engine=_FeatureEngine(),
        strategy=_Strategy(signal),
        ai_agent=_AIAgent(ai),
        risk_manager=_RiskManager(risk),
        execution_engine=_ExecutionEngine(exec_rejected),
        artifact_manager=artifact_manager,
    ).run(PipelineInput(market=market, portfolio=portfolio, histories={"15m": [market], "D1": [market], "H4": [market], "H1": [market]}))
    assert exec_result.stopped_stage == "execution"
