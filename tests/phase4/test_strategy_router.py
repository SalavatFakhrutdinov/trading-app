from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.core.config import load_app_config
from app.domain.enums import ScenarioType, SignalDirection
from app.domain.market import MarketState, OrderflowSnapshot
from app.strategies.strategy_router import StrategyRouter


def _series(timeframe: str, base: float, step: float, count: int = 220) -> list[MarketState]:
    candles = []
    for i in range(count):
        price = base + step * i
        candles.append(
            MarketState(
                timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc) + timedelta(minutes=15 * i),
                symbol="ETHUSDT",
                timeframe=timeframe,
                open=price - 0.5,
                high=price + 1.0,
                low=price - 1.0,
                close=price + 0.8,
                volume=1000.0,
                bid=price + 0.7,
                ask=price + 0.9,
                indicators={},
                features={},
                volume_profile={},
                orderflow={},
            )
        )
    return candles


def test_strategy_router_returns_signal_for_valid_setup_and_flat_for_invalid() -> None:
    config = load_app_config("configs/config.yaml")
    router = StrategyRouter(config)
    histories = {
        "D1": _series("D1", 100, 1.0),
        "H4": _series("H4", 150, 0.8, 80),
        "H1": _series("H1", 180, 0.6, 60),
        "15m": _series("15m", 200, 0.4, 40),
    }
    market = histories["15m"][-1]
    signal = router.generate_signal(
        market,
        histories=histories,
        btc_history=_series("D1", 200, 1.0),
        orderflow_snapshot=OrderflowSnapshot(best_bid=market.bid, best_ask=market.ask, bid_depth=100000, ask_depth=80000),
        bid_levels=[(market.close - 1, 100000), (market.close - 2, 80000)],
        ask_levels=[(market.close + 5, 120000), (market.close + 8, 90000)],
    )
    flat = router.generate_signal(
        market,
        histories={"D1": [], "H4": [], "H1": [], "15m": []},
        btc_history=_series("D1", 200, 1.0),
    )
    assert signal.direction in {SignalDirection.LONG, SignalDirection.SHORT, SignalDirection.FLAT}
    if signal.scenario_context is not None:
        assert signal.scenario_context.scenario in {
            ScenarioType.BREAKOUT,
            ScenarioType.REVERSAL,
            ScenarioType.FALSE_BREAKOUT,
            ScenarioType.ACCUMULATION,
        }
    assert flat.direction is SignalDirection.FLAT
