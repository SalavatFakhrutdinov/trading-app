from __future__ import annotations

from datetime import datetime, timezone

from app.artifacts.artifact_manager import ArtifactManager
from app.artifacts.run_context import RunContext
from app.core.config import load_app_config
from app.domain.decision import AIDecision
from app.domain.enums import AIAction, OrderSide, OrderType, SignalDirection
from app.domain.market import MarketState
from app.domain.order import Order
from app.domain.risk import Portfolio
from app.domain.signal import Signal
from app.execution.execution_engine import ExecutionResult
from app.orchestrator.coordinator import Coordinator
from app.orchestrator.pipeline import PipelineResult
from app.risk.risk_manager import RiskDecision


class _FeatureEngine:
    def compute(self, **kwargs):
        return object()


class _Strategy:
    def generate_signal(self, market, portfolio=None, **kwargs) -> Signal:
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


class _AIAgent:
    async def decide(self, signal, market, portfolio, **kwargs) -> AIDecision:
        return AIDecision(action=AIAction.APPROVE, confidence=0.9, reasoning="ok")


class _RiskManager:
    def assess(self, *, signal, ai_decision, portfolio, market=None) -> RiskDecision:
        return RiskDecision(
            approved=True,
            rejection_reason=None,
            signal=signal,
            ai_decision=ai_decision,
            quantity=1,
            adjusted_entry=signal.entry_price,
            adjusted_sl=signal.stop_loss,
            adjusted_tp=signal.take_profit,
        )


class _ExecutionEngine:
    async def execute(self, order, market=None) -> ExecutionResult:
        return ExecutionResult(True, "filled", 1, 100.2, "paper", order)


class _SpyPipeline:
    def __init__(self) -> None:
        self.calls = []

    async def run(self, pipeline_input) -> PipelineResult:
        self.calls.append(pipeline_input)
        return PipelineResult(stopped_stage="strategy", rejection_reason="flat_signal")


async def test_coordinator_processes_market_update_through_pipeline(tmp_path) -> None:
    config = load_app_config("configs/config.yaml")
    coordinator = Coordinator(
        feature_engine=_FeatureEngine(),
        strategy=_Strategy(),
        ai_agent=_AIAgent(),
        risk_manager=_RiskManager(),
        execution_engine=_ExecutionEngine(),
        artifact_manager=ArtifactManager(RunContext(base_path=tmp_path, run_id="coord-run"), config=config),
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
    result = await coordinator.process_market_update(
        market=market,
        portfolio=Portfolio(balance=10000, equity=10000, open_positions=[], max_drawdown=0),
        histories={"15m": [market], "D1": [market], "H4": [market], "H1": [market]},
    )
    assert result.signal is not None
    assert result.execution_result is not None


async def test_coordinator_is_thin_pipeline_entrypoint(tmp_path) -> None:
    config = load_app_config("configs/config.yaml")
    spy_pipeline = _SpyPipeline()
    coordinator = Coordinator(
        feature_engine=_FeatureEngine(),
        strategy=_Strategy(),
        ai_agent=_AIAgent(),
        risk_manager=_RiskManager(),
        execution_engine=_ExecutionEngine(),
        artifact_manager=ArtifactManager(RunContext(base_path=tmp_path, run_id="coord-spy-run"), config=config),
        pipeline=spy_pipeline,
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
    result = await coordinator.process_market_update(
        market=market,
        portfolio=Portfolio(balance=10000, equity=10000, open_positions=[], max_drawdown=0),
        histories={"15m": [market], "D1": [market], "H4": [market], "H1": [market]},
    )
    assert len(spy_pipeline.calls) == 1
    assert spy_pipeline.calls[0].market == market
    assert result.stopped_stage == "strategy"
