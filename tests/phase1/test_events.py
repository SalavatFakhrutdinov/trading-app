from __future__ import annotations

from datetime import datetime, timezone

from app.core.events import EventBus, SignalEvent
from app.domain.enums import SignalDirection
from app.domain.signal import Signal


async def test_subscribe_and_publish_works() -> None:
    bus = EventBus()
    seen: list[str] = []

    async def handler(event: SignalEvent) -> None:
        seen.append(event.payload.symbol)

    bus.subscribe(SignalEvent, handler)

    await bus.publish(
        SignalEvent(
            payload=Signal(
                symbol="ETHUSDT",
                timestamp=datetime.now(timezone.utc),
                direction=SignalDirection.SHORT,
                strength=0.73,
                entry_price=200.0,
                stop_loss=210.0,
                take_profit=180.0,
                metadata={},
                setup_tags=[],
            )
        )
    )

    assert seen == ["ETHUSDT"]


async def test_async_handler_execution_works() -> None:
    bus = EventBus()
    calls: list[str] = []

    async def async_handler(event: SignalEvent) -> None:
        calls.append(f"async:{event.payload.symbol}")

    def sync_handler(event: SignalEvent) -> None:
        calls.append(f"sync:{event.payload.symbol}")

    bus.subscribe(SignalEvent, async_handler)
    bus.subscribe(SignalEvent, sync_handler)

    await bus.publish(
        SignalEvent(
            payload=Signal(
                symbol="BTCUSDT",
                timestamp=datetime.now(timezone.utc),
                direction=SignalDirection.LONG,
                strength=0.8,
                entry_price=100.0,
                stop_loss=95.0,
                take_profit=120.0,
                metadata={},
                setup_tags=[],
            )
        )
    )

    assert sorted(calls) == ["async:BTCUSDT", "sync:BTCUSDT"]
