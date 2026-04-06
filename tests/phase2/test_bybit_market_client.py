from __future__ import annotations

from datetime import datetime, timezone

import app.ingestion.bybit_market_client as market_module
from app.core.events import EventBus, LiquidationEvent, MarketEvent, OrderBookEvent, TradesEvent
from app.domain.market import MarketState, OrderflowSnapshot
from app.ingestion.bybit_market_client import BybitMarketAggregator


async def test_market_aggregator_combines_inputs_into_canonical_market_state() -> None:
    bus = EventBus()
    aggregator = BybitMarketAggregator(event_bus=bus)
    await aggregator.start()

    seen: list[MarketEvent] = []
    bus.subscribe(MarketEvent, seen.append)

    now = datetime.now(timezone.utc)
    await bus.publish(
        OrderBookEvent(
            source="test",
            symbol="BTCUSDT",
            timestamp=now,
            payload=OrderflowSnapshot(
                best_bid=100.0,
                best_ask=101.0,
                bid_depth=5.0,
                ask_depth=3.0,
                imbalance=0.25,
            ),
        )
    )
    await bus.publish(
        TradesEvent(
            source="test",
            symbol="BTCUSDT",
            timestamp=now,
            payload={
                "buy_volume": 2.0,
                "sell_volume": 1.0,
                "delta": 1.0,
                "cumulative_volume_delta": 1.0,
                "last_price": 100.5,
                "trade_count": 2.0,
                "timestamp": now,
                "trades": [],
            },
        )
    )
    await bus.publish(
        LiquidationEvent(
            source="test",
            symbol="BTCUSDT",
            timestamp=now,
            payload={
                "buy_volume": 200.0,
                "sell_volume": 150.0,
                "timestamp": now,
                "events": [],
            },
        )
    )

    state = aggregator.get_state("BTCUSDT")
    assert state is not None
    assert isinstance(state, MarketState)
    assert state.close == 100.5
    assert state.bid == 100.0
    assert state.ask == 101.0
    assert state.orderflow["cumulative_volume_delta"] == 1.0
    assert state.orderflow["liquidation_buy_volume"] == 200.0
    assert seen

    await aggregator.stop()


def test_market_aggregator_uses_shared_market_state_model() -> None:
    assert market_module.MarketState is MarketState
