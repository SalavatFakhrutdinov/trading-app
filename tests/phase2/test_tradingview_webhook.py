from __future__ import annotations

import httpx

from app.core.events import EventBus, WebhookEvent
from app.ingestion.tradingview_webhook import create_tradingview_app


async def test_tradingview_webhook_accepts_valid_payload_and_publishes_event() -> None:
    bus = EventBus()
    seen: list[WebhookEvent] = []
    bus.subscribe(WebhookEvent, seen.append)

    app = create_tradingview_app(event_bus=bus, secret="secret")
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        response = await client.post(
            "/webhook",
            headers={"x-webhook-secret": "secret"},
            json={"symbol": "BTCUSDT", "timeframe": "1h", "direction": "long"},
        )

    assert response.status_code == 200
    assert response.json() == {"status": "accepted"}
    assert seen[-1].payload["symbol"] == "BTCUSDT"


async def test_tradingview_webhook_rejects_invalid_secret() -> None:
    bus = EventBus()
    app = create_tradingview_app(event_bus=bus, secret="secret")
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        response = await client.post(
            "/webhook",
            headers={"x-webhook-secret": "wrong"},
            json={"symbol": "BTCUSDT"},
        )

    assert response.status_code == 403
