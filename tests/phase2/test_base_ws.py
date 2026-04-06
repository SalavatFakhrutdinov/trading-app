from __future__ import annotations

import asyncio
import json

from app.core.retry import RetryPolicy
from app.ingestion.base_ws import BaseWebSocketClient


class FakeWebSocket:
    def __init__(self, messages: list[str], *, fail_after_messages: bool = False) -> None:
        self._messages = messages
        self._fail_after_messages = fail_after_messages
        self.sent: list[str] = []
        self.closed = False

    async def send(self, message: str) -> None:
        self.sent.append(message)

    async def close(self) -> None:
        self.closed = True

    def __aiter__(self):
        return self._iterate()

    async def _iterate(self):
        for message in self._messages:
            yield message
        if self._fail_after_messages:
            raise RuntimeError("disconnect")


class RecordingClient(BaseWebSocketClient):
    def __init__(self, *, websocket_factory, sleep_func, stop_after_first_message: bool = False) -> None:
        super().__init__(
            name="test_ws",
            url="wss://example.test/ws",
            retry_policy=RetryPolicy(max_attempts=3, initial_delay=0.1, max_delay=0.5),
            max_reconnect_attempts=2,
            websocket_factory=websocket_factory,
            sleep_func=sleep_func,
        )
        self.messages: list[dict[str, str]] = []
        self.connect_calls = 0
        self.disconnect_calls = 0
        self.stop_after_first_message = stop_after_first_message

    async def on_connect(self) -> None:
        self.connect_calls += 1

    async def on_disconnect(self, exc: Exception | None) -> None:
        self.disconnect_calls += 1

    def build_subscribe_messages(self) -> list[dict[str, str]]:
        return [{"op": "subscribe", "channel": "demo"}]

    async def handle_message(self, message: dict[str, str] | str) -> None:
        if isinstance(message, dict):
            self.messages.append(message)
            if self.stop_after_first_message:
                self.request_shutdown()


async def test_base_ws_dispatches_messages_and_subscribes() -> None:
    fake_ws = FakeWebSocket([json.dumps({"kind": "tick"})])

    async def websocket_factory(_: str) -> FakeWebSocket:
        return fake_ws

    async def sleep_func(_: float) -> None:
        raise AssertionError("sleep should not be called")

    client = RecordingClient(
        websocket_factory=websocket_factory,
        sleep_func=sleep_func,
        stop_after_first_message=True,
    )
    task = asyncio.create_task(client._run_forever())
    await task

    assert client.connect_calls == 1
    assert client.messages == [{"kind": "tick"}]
    assert fake_ws.sent == ['{"op": "subscribe", "channel": "demo"}']


async def test_base_ws_reconnects_with_backoff() -> None:
    sockets = [
        FakeWebSocket([json.dumps({"kind": "first"})], fail_after_messages=True),
        FakeWebSocket([json.dumps({"kind": "second"})]),
    ]
    sleep_calls: list[float] = []

    async def websocket_factory(_: str) -> FakeWebSocket:
        return sockets.pop(0)

    async def sleep_func(delay: float) -> None:
        sleep_calls.append(delay)
        if len(sleep_calls) >= 1:
            client.request_shutdown()

    client = RecordingClient(websocket_factory=websocket_factory, sleep_func=sleep_func)
    await client._run_forever()

    assert client.messages[0] == {"kind": "first"}
    assert sleep_calls == [0.1]
    assert client.disconnect_calls >= 1
