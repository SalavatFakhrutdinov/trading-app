"""Bybit liquidation websocket client."""

from __future__ import annotations

from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from typing import Any
from typing import Deque

from app.core.events import EventBus, LiquidationEvent
from app.core.retry import RetryPolicy
from app.ingestion.base_ws import BaseWebSocketClient, SleepFunc, WebSocketFactory


class BybitLiquidationClient(BaseWebSocketClient):
    """Tracks recent liquidation activity for later orderflow features."""

    def __init__(
        self,
        *,
        event_bus: EventBus,
        symbols: list[str],
        url: str,
        window_seconds: int = 300,
        retry_policy: RetryPolicy | None = None,
        max_reconnect_attempts: int | None = None,
        websocket_factory: WebSocketFactory | None = None,
        sleep_func: SleepFunc | None = None,
    ) -> None:
        super().__init__(
            name="bybit_liquidations",
            url=url,
            retry_policy=retry_policy,
            max_reconnect_attempts=max_reconnect_attempts,
            websocket_factory=websocket_factory,
            sleep_func=sleep_func,
        )
        self._event_bus = event_bus
        self._symbols = symbols
        self._window = timedelta(seconds=window_seconds)
        self._events: dict[str, Deque[dict[str, Any]]] = defaultdict(deque)

    def build_subscribe_messages(self) -> list[dict[str, Any]]:
        return [{"op": "subscribe", "args": [f"liquidation.{symbol}" for symbol in self._symbols]}]

    async def handle_message(self, message: dict[str, Any] | str) -> None:
        if not isinstance(message, dict):
            return
        topic = message.get("topic")
        if not isinstance(topic, str) or not topic.startswith("liquidation."):
            return

        symbol = topic.split(".")[-1]
        items = message.get("data")
        if isinstance(items, dict):
            items = [items]
        if not isinstance(items, list):
            return

        normalized = [self._normalize_event(item) for item in items if isinstance(item, dict)]
        normalized = [event for event in normalized if event is not None]
        if not normalized:
            return

        symbol_events = self._events[symbol]
        for event in normalized:
            symbol_events.append(event)
        self._prune(symbol_events, normalized[-1]["timestamp"])

        buy_volume = sum(event["notional"] for event in symbol_events if event["side"] == "buy")
        sell_volume = sum(event["notional"] for event in symbol_events if event["side"] == "sell")

        await self._event_bus.publish(
            LiquidationEvent(
                source=self.name,
                symbol=symbol,
                payload={
                    "events": list(symbol_events),
                    "buy_volume": buy_volume,
                    "sell_volume": sell_volume,
                    "event_count": float(len(symbol_events)),
                    "timestamp": normalized[-1]["timestamp"],
                },
            )
        )

    def get_recent_stats(self, symbol: str) -> dict[str, float]:
        events = self._events.get(symbol, deque())
        return {
            "buy_volume": sum(event["notional"] for event in events if event["side"] == "buy"),
            "sell_volume": sum(event["notional"] for event in events if event["side"] == "sell"),
            "event_count": float(len(events)),
        }

    def _normalize_event(self, item: dict[str, Any]) -> dict[str, Any] | None:
        side_raw = item.get("S") or item.get("side")
        if side_raw is None:
            return None
        side = str(side_raw).lower()
        if side not in {"buy", "sell"}:
            return None
        price = float(item.get("p") or item.get("price"))
        size = float(item.get("v") or item.get("size"))
        timestamp_value = item.get("T") or item.get("updatedTime") or item.get("timestamp")
        return {
            "side": side,
            "price": price,
            "size": size,
            "timestamp": self._coerce_timestamp(timestamp_value),
            "notional": price * size,
        }

    def _prune(self, events: Deque[dict[str, Any]], latest_timestamp: datetime) -> None:
        cutoff = latest_timestamp - self._window
        while events and events[0]["timestamp"] < cutoff:
            events.popleft()

    def _coerce_timestamp(self, value: Any) -> datetime:
        if isinstance(value, (int, float)):
            return datetime.fromtimestamp(value / 1000, tz=timezone.utc)
        return datetime.now(timezone.utc)
