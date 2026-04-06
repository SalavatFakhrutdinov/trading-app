"""TradingView webhook ingestion endpoint."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, FastAPI, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.core.events import EventBus, WebhookEvent


class TradingViewWebhookPayload(BaseModel):
    model_config = ConfigDict(extra="allow")

    symbol: str = Field(min_length=1)
    timeframe: str | None = None
    direction: str | None = None
    trigger: str | None = None
    exchange: str | None = None
    timestamp: datetime | None = None
    token: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


def create_tradingview_router(
    *,
    event_bus: EventBus,
    secret: str | None = None,
    path: str = "/webhook",
) -> APIRouter:
    router = APIRouter()

    @router.post(path)
    async def webhook(
        payload: TradingViewWebhookPayload,
        x_webhook_secret: str | None = Header(default=None),
        authorization: str | None = Header(default=None),
    ) -> dict[str, str]:
        if secret is not None:
            provided = (
                x_webhook_secret
                or _extract_bearer_token(authorization)
                or payload.token
            )
            if provided != secret:
                raise HTTPException(status_code=403, detail="Invalid webhook secret")

        normalized = _normalize_payload(payload)
        await event_bus.publish(
            WebhookEvent(
                source="tradingview_webhook",
                payload=normalized,
            )
        )
        return {"status": "accepted"}

    return router


def create_tradingview_app(
    *,
    event_bus: EventBus,
    secret: str | None = None,
    path: str = "/webhook",
) -> FastAPI:
    app = FastAPI()
    app.include_router(create_tradingview_router(event_bus=event_bus, secret=secret, path=path))
    return app


def _normalize_payload(payload: TradingViewWebhookPayload) -> dict[str, Any]:
    raw = payload.model_dump()
    extras = {
        key: value
        for key, value in raw.items()
        if key
        not in {"symbol", "timeframe", "direction", "trigger", "exchange", "timestamp", "token", "metadata"}
    }
    metadata = dict(payload.metadata)
    metadata.update(extras)
    return {
        "symbol": payload.symbol,
        "timeframe": payload.timeframe,
        "direction": payload.direction,
        "trigger": payload.trigger,
        "exchange": payload.exchange,
        "timestamp": payload.timestamp or datetime.now(timezone.utc),
        "metadata": metadata,
    }


def _extract_bearer_token(authorization: str | None) -> str | None:
    if authorization is None:
        return None
    prefix = "Bearer "
    if not authorization.startswith(prefix):
        return None
    return authorization[len(prefix) :]
