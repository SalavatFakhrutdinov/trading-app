"""Reusable async websocket client foundation."""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator, Awaitable, Callable
from typing import Any, Protocol

import websockets

from app.core.logger import get_logger
from app.core.retry import RetryPolicy


class WebSocketConnection(Protocol):
    async def send(self, message: str) -> None: ...

    async def close(self) -> None: ...

    def __aiter__(self) -> AsyncIterator[str | bytes]: ...


WebSocketFactory = Callable[[str], Awaitable[WebSocketConnection]]
SleepFunc = Callable[[float], Awaitable[None]]


class BaseWebSocketClient:
    """Lifecycle-aware websocket client with reconnect support."""

    def __init__(
        self,
        *,
        name: str,
        url: str,
        retry_policy: RetryPolicy | None = None,
        max_reconnect_attempts: int | None = None,
        websocket_factory: WebSocketFactory | None = None,
        sleep_func: SleepFunc | None = None,
    ) -> None:
        self.name = name
        self.url = url
        self.retry_policy = retry_policy or RetryPolicy()
        self.max_reconnect_attempts = max_reconnect_attempts
        self._websocket_factory = websocket_factory or self._default_websocket_factory
        self._sleep = sleep_func or asyncio.sleep
        self._logger = get_logger(f"app.ingestion.{name}")
        self._stop_event = asyncio.Event()
        self._runner_task: asyncio.Task[None] | None = None
        self._connection: WebSocketConnection | None = None

    async def start(self) -> None:
        if self._runner_task is not None and not self._runner_task.done():
            return
        self._stop_event.clear()
        self._runner_task = asyncio.create_task(self._run_forever(), name=f"{self.name}-ws")

    async def stop(self) -> None:
        self.request_shutdown()
        await self._close_connection()
        if self._runner_task is None:
            return
        await asyncio.gather(self._runner_task, return_exceptions=True)
        self._runner_task = None

    def request_shutdown(self) -> None:
        self._stop_event.set()

    async def connect(self) -> None:
        self._connection = await self._websocket_factory(self.url)

    async def disconnect(self) -> None:
        await self._close_connection()

    async def on_connect(self) -> None:
        """Hook called after a websocket connection is established."""

    async def on_disconnect(self, exc: Exception | None) -> None:
        """Hook called after a websocket disconnect."""

    def build_subscribe_messages(self) -> list[dict[str, Any] | str]:
        """Return messages to be sent after connect."""
        return []

    async def handle_message(self, message: dict[str, Any] | str) -> None:
        """Process a decoded websocket message."""

    async def _run_forever(self) -> None:
        reconnect_attempt = 0
        while not self._stop_event.is_set():
            disconnect_error: Exception | None = None
            try:
                await self.connect()
                reconnect_attempt = 0
                self._logger.info("websocket connected", extra={"url": self.url})
                await self.on_connect()
                await self._send_subscriptions()
                await self._receive_loop()
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                disconnect_error = exc
                self._logger.warning(
                    "websocket loop failed",
                    extra={"url": self.url, "error_type": type(exc).__name__},
                    exc_info=exc,
                )
            finally:
                await self.on_disconnect(disconnect_error)
                await self._close_connection()

            if self._stop_event.is_set():
                break

            reconnect_attempt += 1
            if (
                self.max_reconnect_attempts is not None
                and reconnect_attempt > self.max_reconnect_attempts
            ):
                self._logger.error(
                    "websocket reconnect limit reached",
                    extra={"attempts": reconnect_attempt, "url": self.url},
                )
                break

            delay = self._compute_delay(reconnect_attempt)
            self._logger.info(
                "websocket reconnect scheduled",
                extra={"attempt": reconnect_attempt, "delay_seconds": delay},
            )
            await self._sleep(delay)

    async def _send_subscriptions(self) -> None:
        if self._connection is None:
            return
        for message in self.build_subscribe_messages():
            raw_message = message if isinstance(message, str) else json.dumps(message)
            await self._connection.send(raw_message)

    async def _receive_loop(self) -> None:
        if self._connection is None:
            return

        async for raw_message in self._connection:
            if self._stop_event.is_set():
                break

            decoded = self._decode_message(raw_message)
            if decoded is None:
                continue
            await self.handle_message(decoded)

    def _decode_message(self, raw_message: str | bytes) -> dict[str, Any] | str | None:
        if isinstance(raw_message, bytes):
            raw_message = raw_message.decode("utf-8")

        if not isinstance(raw_message, str):
            return None

        try:
            return json.loads(raw_message)
        except json.JSONDecodeError:
            self._logger.debug("non-json websocket message received")
            return raw_message

    async def _close_connection(self) -> None:
        if self._connection is None:
            return
        try:
            await self._connection.close()
        finally:
            self._connection = None

    def _compute_delay(self, attempt: int) -> float:
        delay = self.retry_policy.initial_delay * (
            self.retry_policy.backoff_factor ** max(attempt - 1, 0)
        )
        return min(delay, self.retry_policy.max_delay)

    async def _default_websocket_factory(self, url: str) -> WebSocketConnection:
        return await websockets.connect(url)
