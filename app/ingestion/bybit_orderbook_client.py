"""Bybit orderbook websocket client."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from app.core.events import EventBus, OrderBookEvent
from app.core.retry import RetryPolicy
from app.domain.market import OrderflowSnapshot
from app.ingestion.base_ws import BaseWebSocketClient, SleepFunc, WebSocketFactory


@dataclass(slots=True)
class _OrderBookState:
    bids: dict[float, float] = field(default_factory=dict)
    asks: dict[float, float] = field(default_factory=dict)
    updated_at: datetime | None = None


class BybitOrderBookClient(BaseWebSocketClient):
    """Maintains top-of-book state for Bybit orderbook streams."""

    def __init__(
        self,
        *,
        event_bus: EventBus,
        symbols: list[str],
        url: str,
        depth: int = 50,
        retry_policy: RetryPolicy | None = None,
        max_reconnect_attempts: int | None = None,
        websocket_factory: WebSocketFactory | None = None,
        sleep_func: SleepFunc | None = None,
    ) -> None:
        super().__init__(
            name="bybit_orderbook",
            url=url,
            retry_policy=retry_policy,
            max_reconnect_attempts=max_reconnect_attempts,
            websocket_factory=websocket_factory,
            sleep_func=sleep_func,
        )
        self._event_bus = event_bus
        self._symbols = symbols
        self._depth = depth
        self._books: dict[str, _OrderBookState] = {}

    def build_subscribe_messages(self) -> list[dict[str, Any]]:
        return [{"op": "subscribe", "args": [f"orderbook.{self._depth}.{symbol}" for symbol in self._symbols]}]

    async def handle_message(self, message: dict[str, Any] | str) -> None:
        if not isinstance(message, dict):
            return
        topic = message.get("topic")
        if not isinstance(topic, str) or not topic.startswith("orderbook."):
            return

        symbol = topic.split(".")[-1]
        state = self._books.setdefault(symbol, _OrderBookState())
        payload = message.get("data")
        if not isinstance(payload, dict):
            return

        message_type = str(message.get("type", "snapshot"))
        if message_type == "snapshot":
            state.bids.clear()
            state.asks.clear()

        self._apply_levels(state.bids, payload.get("b", []))
        self._apply_levels(state.asks, payload.get("a", []))

        timestamp = payload.get("ts") or message.get("ts")
        state.updated_at = self._coerce_timestamp(timestamp)

        snapshot = self._build_snapshot(state)
        await self._event_bus.publish(
            OrderBookEvent(
                source=self.name,
                symbol=symbol,
                payload=snapshot,
            )
        )

    def get_snapshot(self, symbol: str) -> OrderflowSnapshot | None:
        state = self._books.get(symbol)
        if state is None:
            return None
        return self._build_snapshot(state)

    def _apply_levels(self, target: dict[float, float], levels: Any) -> None:
        if not isinstance(levels, list):
            return
        for level in levels:
            if not isinstance(level, (list, tuple)) or len(level) < 2:
                continue
            price = float(level[0])
            size = float(level[1])
            if size <= 0:
                target.pop(price, None)
            else:
                target[price] = size

    def _build_snapshot(self, state: _OrderBookState) -> OrderflowSnapshot:
        sorted_bids = sorted(state.bids.items(), key=lambda item: item[0], reverse=True)
        sorted_asks = sorted(state.asks.items(), key=lambda item: item[0])
        best_bid = sorted_bids[0][0] if sorted_bids else None
        best_ask = sorted_asks[0][0] if sorted_asks else None
        bid_depth = sum(size for _, size in sorted_bids[: self._depth])
        ask_depth = sum(size for _, size in sorted_asks[: self._depth])
        total_depth = bid_depth + ask_depth
        imbalance = None
        if total_depth > 0:
            imbalance = (bid_depth - ask_depth) / total_depth

        metadata = {
            "top_bid_size": sorted_bids[0][1] if sorted_bids else 0.0,
            "top_ask_size": sorted_asks[0][1] if sorted_asks else 0.0,
            "levels": float(min(len(sorted_bids), len(sorted_asks))),
        }
        return OrderflowSnapshot(
            best_bid=best_bid,
            best_ask=best_ask,
            bid_depth=bid_depth,
            ask_depth=ask_depth,
            imbalance=imbalance,
            metadata=metadata,
        )

    def _coerce_timestamp(self, value: Any) -> datetime:
        if isinstance(value, (int, float)):
            return datetime.fromtimestamp(value / 1000, tz=timezone.utc)
        return datetime.now(timezone.utc)
