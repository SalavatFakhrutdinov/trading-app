from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.core.config import load_app_config
from app.domain.market import MarketState, OrderflowSnapshot
from app.features.indicators import FeatureEngine


def test_feature_engine_processes_normalized_market_inputs() -> None:
    config = load_app_config("configs/config.yaml")
    engine = FeatureEngine(config)
    history = [
        MarketState(
            timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc) + timedelta(minutes=index),
            symbol="BTCUSDT",
            timeframe="1m",
            open=100.0 + index,
            high=101.0 + index,
            low=99.0 + index,
            close=100.5 + index,
            volume=1000.0 + index,
            bid=100.4 + index,
            ask=100.6 + index,
            indicators={},
            features={},
            volume_profile={},
            orderflow={},
        )
        for index in range(220)
    ]
    snapshot = OrderflowSnapshot(
        best_bid=319.4,
        best_ask=319.6,
        bid_depth=150_000.0,
        ask_depth=100_000.0,
        imbalance=0.2,
        cumulative_volume_delta=40.0,
        liquidation_buy_volume=50_000.0,
        liquidation_sell_volume=20_000.0,
    )
    trades = [
        {
            "side": "buy",
            "size": 1000.0,
            "price": 319.5,
            "notional": 319_500.0,
            "timestamp": history[-1].timestamp - timedelta(seconds=10),
        },
        {
            "side": "sell",
            "size": 200.0,
            "price": 319.4,
            "notional": 63_880.0,
            "timestamp": history[-1].timestamp,
        },
    ]

    features = engine.compute(
        market_history=history,
        orderflow_snapshot=snapshot,
        trades=trades,
        bid_levels=[(319.4, 90_000.0), (319.3, 60_000.0)],
        ask_levels=[(319.6, 120_000.0), (319.7, 70_000.0)],
        level_price=319.0,
    )

    assert features.indicators["sma_fast"] is not None
    assert features.indicators["sma_slow"] is not None
    assert features.orderflow["net_delta"] == 800.0
    assert features.orderflow["cumulative_volume_delta"] == 840.0
    assert features.imbalance.imbalance_ratio is not None
    assert features.liquidity_clusters is not None
