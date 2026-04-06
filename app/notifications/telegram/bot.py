"""Telegram bot client abstractions.

This module provides async notification transport only. It does not contain
business logic and remains fully mockable for offline tests.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, Protocol
from urllib import request


class TelegramBotError(Exception):
    """Raised when Telegram delivery fails."""


@dataclass(frozen=True, slots=True)
class TelegramSendResult:
    sent: bool
    channel: str = "telegram"
    message_type: str = "text"
    error: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


class TelegramBotClient(Protocol):
    async def send_text(self, *, chat_id: str, text: str) -> TelegramSendResult: ...

    async def send_photo(
        self,
        *,
        chat_id: str,
        caption: str,
        image_bytes: bytes,
        filename: str = "chart.svg",
    ) -> TelegramSendResult: ...


class FakeTelegramBotClient:
    """Offline fake bot client for tests."""

    def __init__(self) -> None:
        self.sent_messages: list[dict[str, Any]] = []

    async def send_text(self, *, chat_id: str, text: str) -> TelegramSendResult:
        self.sent_messages.append({"type": "text", "chat_id": chat_id, "text": text})
        return TelegramSendResult(sent=True, message_type="text")

    async def send_photo(
        self,
        *,
        chat_id: str,
        caption: str,
        image_bytes: bytes,
        filename: str = "chart.svg",
    ) -> TelegramSendResult:
        self.sent_messages.append(
            {
                "type": "photo",
                "chat_id": chat_id,
                "caption": caption,
                "image_bytes": image_bytes,
                "filename": filename,
            }
        )
        return TelegramSendResult(sent=True, message_type="photo")


class HTTPTelegramBotClient:
    """Minimal async-friendly Telegram HTTP adapter with injectable transport.

    The default transport uses stdlib HTTP requests and is intended for future
    runtime wiring, not for tests.
    """

    def __init__(
        self,
        *,
        bot_token: str,
        transport: Callable[[str, str, dict[str, Any]], Awaitable[dict[str, Any]]] | None = None,
    ) -> None:
        self._bot_token = bot_token
        self._transport = transport or _default_transport

    async def send_text(self, *, chat_id: str, text: str) -> TelegramSendResult:
        payload = {"chat_id": chat_id, "text": text}
        response = await self._transport(self._method_url("sendMessage"), "application/json", payload)
        return _map_response(response, message_type="text")

    async def send_photo(
        self,
        *,
        chat_id: str,
        caption: str,
        image_bytes: bytes,
        filename: str = "chart.svg",
    ) -> TelegramSendResult:
        payload = {
            "chat_id": chat_id,
            "caption": caption,
            "photo_base64": image_bytes.decode("utf-8", errors="ignore"),
            "filename": filename,
        }
        response = await self._transport(self._method_url("sendPhoto"), "application/json", payload)
        return _map_response(response, message_type="photo")

    def _method_url(self, method: str) -> str:
        return f"https://api.telegram.org/bot{self._bot_token}/{method}"


async def _default_transport(url: str, content_type: str, payload: dict[str, Any]) -> dict[str, Any]:
    body = json.dumps(payload).encode("utf-8")
    req = request.Request(url, data=body, headers={"Content-Type": content_type}, method="POST")
    try:
        with request.urlopen(req, timeout=10) as response:
            return json.loads(response.read().decode("utf-8"))
    except Exception as exc:  # pragma: no cover - runtime-only path
        raise TelegramBotError(str(exc)) from exc


def _map_response(response: dict[str, Any], *, message_type: str) -> TelegramSendResult:
    ok = bool(response.get("ok", False))
    return TelegramSendResult(
        sent=ok,
        message_type=message_type,
        error=None if ok else str(response.get("description", "telegram_send_failed")),
        metadata={"response": response},
    )
