from __future__ import annotations

from app.core.events import EventBus, OrderBookEvent
from app.ingestion.bybit_orderbook_client import BybitOrderBookClient


async def test_orderbook_client_parses_snapshot_and_delta() -> None:
    bus = EventBus()
    seen: list[OrderBookEvent] = []
    bus.subscribe(OrderBookEvent, seen.append)

    client = BybitOrderBookClient(
        event_bus=bus,
        symbols=["BTCUSDT"],
        url="wss://example.test/ws",
        depth=2,
    )

    await client.handle_message(
        {
            "topic": "orderbook.2.BTCUSDT",
            "type": "snapshot",
            "data": {
                "b": [["100", "2"], ["99", "3"]],
                "a": [["101", "1"], ["102", "4"]],
            },
            "ts": 1_700_000_000_000,
        }
    )
    await client.handle_message(
        {
            "topic": "orderbook.2.BTCUSDT",
            "type": "delta",
            "data": {
                "b": [["100", "0"], ["98", "5"]],
                "a": [["101", "2"]],
            },
            "ts": 1_700_000_001_000,
        }
    )

    snapshot = client.get_snapshot("BTCUSDT")
    assert snapshot is not None
    assert snapshot.best_bid == 99.0
    assert snapshot.best_ask == 101.0
    assert snapshot.bid_depth == 8.0
    assert snapshot.ask_depth == 6.0
    assert len(seen) == 2
    assert seen[-1].symbol == "BTCUSDT"
