from __future__ import annotations

from app.core.events import EventBus, LiquidationEvent
from app.ingestion.bybit_liquidation_client import BybitLiquidationClient


async def test_liquidation_client_parses_and_accumulates_stats() -> None:
    bus = EventBus()
    seen: list[LiquidationEvent] = []
    bus.subscribe(LiquidationEvent, seen.append)

    client = BybitLiquidationClient(
        event_bus=bus,
        symbols=["BTCUSDT"],
        url="wss://example.test/ws",
        window_seconds=600,
    )

    await client.handle_message(
        {
            "topic": "liquidation.BTCUSDT",
            "data": [
                {"S": "Buy", "p": "100", "v": "2", "T": 1_700_000_000_000},
                {"S": "Sell", "p": "101", "v": "1", "T": 1_700_000_001_000},
            ],
        }
    )

    stats = client.get_recent_stats("BTCUSDT")
    assert stats["buy_volume"] == 200.0
    assert stats["sell_volume"] == 101.0
    assert stats["event_count"] == 2.0
    assert seen[-1].payload["buy_volume"] == 200.0
