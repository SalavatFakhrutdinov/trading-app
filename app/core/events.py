"""Async in-process event bus foundation."""

from __future__ import annotations

import asyncio
import inspect
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable, DefaultDict, TypeVar
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field

from app.core.errors import EventBusError
from app.domain.decision import AIDecision
from app.domain.market import MarketState, OrderflowSnapshot
from app.domain.order import Order
from app.domain.signal import Signal
from app.domain.trade import Trade

EventT = TypeVar("EventT", bound="Event")
EventHandler = Callable[[EventT], Awaitable[None] | None]


class Event(BaseModel):
    """Base event model used across the application."""

    model_config = ConfigDict(extra="forbid")

    event_id: str = Field(default_factory=lambda: str(uuid4()))
    event_type: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    source: str | None = None
    correlation_id: str | None = None


class MarketEvent(Event):
    event_type: str = "market"
    payload: MarketState


class OrderBookEvent(Event):
    event_type: str = "orderbook"
    symbol: str
    payload: OrderflowSnapshot


class TradesEvent(Event):
    event_type: str = "trades"
    symbol: str
    payload: dict[str, Any]


class LiquidationEvent(Event):
    event_type: str = "liquidation"
    symbol: str
    payload: dict[str, Any]


class WebhookEvent(Event):
    event_type: str = "webhook"
    payload: dict[str, Any]


class SignalEvent(Event):
    event_type: str = "signal"
    payload: Signal


class DecisionEvent(Event):
    event_type: str = "decision"
    payload: AIDecision


class OrderEvent(Event):
    event_type: str = "order"
    payload: Order


class TradeEvent(Event):
    event_type: str = "trade"
    payload: Trade


class EventBus:
    """Lightweight async event bus with typed subscriptions."""

    def __init__(self) -> None:
        self._handlers: DefaultDict[type[Event], set[EventHandler[Any]]] = defaultdict(set)

    def subscribe(self, event_type: type[EventT], handler: EventHandler[EventT]) -> None:
        self._handlers[event_type].add(handler)  # type: ignore[arg-type]

    def unsubscribe(self, event_type: type[EventT], handler: EventHandler[EventT]) -> None:
        handlers = self._handlers.get(event_type)
        if not handlers:
            return
        handlers.discard(handler)  # type: ignore[arg-type]
        if not handlers:
            del self._handlers[event_type]

    async def publish(self, event: Event) -> None:
        handlers = set(self._handlers.get(type(event), set()))
        handlers.update(self._handlers.get(Event, set()))

        try:
            await asyncio.gather(*(self._invoke(handler, event) for handler in handlers))
        except Exception as exc:
            raise EventBusError(f"Failed to publish event {event.event_type}") from exc

    async def _invoke(self, handler: EventHandler[Any], event: Event) -> None:
        result = handler(event)
        if inspect.isawaitable(result):
            await result
