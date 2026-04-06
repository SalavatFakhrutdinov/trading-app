from __future__ import annotations

from datetime import datetime, timezone

from app.ai.agent import AIAgent
from app.ai.model_client import MockModelClient
from app.artifacts.artifact_manager import ArtifactManager
from app.artifacts.run_context import RunContext
from app.core.config import load_app_config
from app.domain.market import MarketState
from app.domain.risk import Portfolio
from app.execution.execution_engine import get_execution_engine
from app.features.indicators import FeatureEngine
from app.orchestrator.coordinator import Coordinator
from app.risk.risk_manager import RiskManager
from app.strategies.strategy_router import StrategyRouter


async def test_phase10_mocked_end_to_end_flow(tmp_path) -> None:
    config = load_app_config("configs/config.yaml")
    coordinator = Coordinator(
        feature_engine=FeatureEngine(config),
        strategy=StrategyRouter(config),
        ai_agent=AIAgent(config=config, model_client=MockModelClient(response={"action": "APPROVE", "confidence": 0.9, "reasoning": "ok"})),
        risk_manager=RiskManager(config),
        execution_engine=get_execution_engine(config),
        artifact_manager=ArtifactManager(RunContext(base_path=tmp_path, run_id="integration-run"), config=config),
    )
    market = MarketState(
        timestamp=datetime.now(timezone.utc),
        symbol="ETHUSDT",
        timeframe="15m",
        open=100,
        high=101,
        low=99,
        close=100,
        volume=1000,
        bid=99.9,
        ask=100.1,
    )
    d1 = MarketState(
        timestamp=datetime.now(timezone.utc),
        symbol="ETHUSDT",
        timeframe="D1",
        open=98,
        high=102,
        low=96,
        close=100,
        volume=2000,
    )
    histories = {"15m": [market] * 20, "D1": [d1] * 20, "H4": [market] * 20, "H1": [market] * 20}
    result = await coordinator.process_market_update(
        market=market,
        portfolio=Portfolio(balance=10000, equity=10000, open_positions=[], max_drawdown=0),
        histories=histories,
        btc_history=[d1] * 20,
    )
    assert result is not None
    assert result.stopped_stage in {None, "strategy", "ai", "risk", "execution"}
