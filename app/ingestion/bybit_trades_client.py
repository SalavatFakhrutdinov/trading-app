"""Bybit public trades websocket client."""

from __future__ import annotations

from collections import defaultdict, deque
from datetime import datetime, timezone
from typing import Any
from typing import Deque

from app.core.events import EventBus, TradesEvent
from app.core.retry import RetryPolicy
from app.ingestion.base_ws import BaseWebSocketClient, SleepFunc, WebSocketFactory


class BybitTradesClient(BaseWebSocketClient):
    """Collects recent trades for later tape and delta analysis."""

    def __init__(
        self,
        *,
        event_bus: EventBus,
        symbols: list[str],
        url: str,
        buffer_size: int = 500,
        retry_policy: RetryPolicy | None = None,
        max_reconnect_attempts: int | None = None,
        websocket_factory: WebSocketFactory | None = None,
        sleep_func: SleepFunc | None = None,
    ) -> None:
        super().__init__(
            name="bybit_trades",
            url=url,
            retry_policy=retry_policy,
            max_reconnect_attempts=max_reconnect_attempts,
            websocket_factory=websocket_factory,
            sleep_func=sleep_func,
        )
        self._event_bus = event_bus
        self._symbols = symbols
        self._buffers: dict[str, Deque[dict[str, Any]]] = defaultdict(lambda: deque(maxlen=buffer_size))
        self._buffer_size = buffer_size
        self._cumulative_delta: dict[str, float] = defaultdict(float)

    def build_subscribe_messages(self) -> list[dict[str, Any]]:
        return [{"op": "subscribe", "args": [f"publicTrade.{symbol}" for symbol in self._symbols]}]

    async def handle_message(self, message: dict[str, Any] | str) -> None:
        if not isinstance(message, dict):
            return
        topic = message.get("topic")
        if not isinstance(topic, str) or not topic.startswith("publicTrade."):
            return

        symbol = topic.split(".")[-1]
        trades_payload = message.get("data")
        if not isinstance(trades_payload, list):
            return

        normalized = [self._normalize_trade(item) for item in trades_payload if isinstance(item, dict)]
        normalized = [trade for trade in normalized if trade is not None]
        if not normalized:
            return

        buffer = self._buffers[symbol]
        buy_volume = 0.0
        sell_volume = 0.0
        for trade in normalized:
            buffer.append(trade)
            if trade["side"] == "buy":
                buy_volume += trade["size"]
                self._cumulative_delta[symbol] += trade["size"]
            else:
                sell_volume += trade["size"]
                self._cumulative_delta[symbol] -= trade["size"]

        last_trade = normalized[-1]
        await self._event_bus.publish(
            TradesEvent(
                source=self.name,
                symbol=symbol,
                payload={
                    "trades": normalized,
                    "buy_volume": buy_volume,
                    "sell_volume": sell_volume,
                    "delta": buy_volume - sell_volume,
                    "cumulative_volume_delta": self._cumulative_delta[symbol],
                    "last_price": last_trade["price"],
                    "trade_count": float(len(normalized)),
                    "buffer_size": float(len(buffer)),
                    "timestamp": last_trade["timestamp"],
                },
            )
        )

    def get_recent_trades(self, symbol: str) -> list[dict[str, Any]]:
        return list(self._buffers.get(symbol, deque(maxlen=self._buffer_size)))

    def _normalize_trade(self, trade: dict[str, Any]) -> dict[str, Any] | None:
        side_raw = trade.get("S") or trade.get("side")
        if side_raw is None:
            return None
        side = str(side_raw).lower()
        if side not in {"buy", "sell"}:
            return None
        price = float(trade.get("p") or trade.get("price"))
        size = float(trade.get("v") or trade.get("size"))
        timestamp_value = trade.get("T") or trade.get("timestamp")
        timestamp = self._coerce_timestamp(timestamp_value)
        return {
            "trade_id": str(trade.get("i") or trade.get("trade_id") or ""),
            "price": price,
            "size": size,
            "side": side,
            "timestamp": timestamp,
            "notional": price * size,
        }

    def _coerce_timestamp(self, value: Any) -> datetime:
        if isinstance(value, (int, float)):
            return datetime.fromtimestamp(value / 1000, tz=timezone.utc)
        return datetime.now(timezone.utc)
