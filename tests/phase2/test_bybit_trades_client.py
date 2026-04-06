from __future__ import annotations

from app.core.events import EventBus, TradesEvent
from app.ingestion.bybit_trades_client import BybitTradesClient


async def test_trades_client_parses_trades_and_buffers_them() -> None:
    bus = EventBus()
    seen: list[TradesEvent] = []
    bus.subscribe(TradesEvent, seen.append)

    client = BybitTradesClient(
        event_bus=bus,
        symbols=["BTCUSDT"],
        url="wss://example.test/ws",
        buffer_size=3,
    )

    await client.handle_message(
        {
            "topic": "publicTrade.BTCUSDT",
            "data": [
                {"S": "Buy", "p": "100", "v": "2", "T": 1_700_000_000_000, "i": "1"},
                {"S": "Sell", "p": "101", "v": "1", "T": 1_700_000_001_000, "i": "2"},
            ],
        }
    )

    recent = client.get_recent_trades("BTCUSDT")
    assert [trade["trade_id"] for trade in recent] == ["1", "2"]
    assert seen[-1].payload["delta"] == 1.0
    assert seen[-1].payload["cumulative_volume_delta"] == 1.0
    assert seen[-1].payload["last_price"] == 101.0
