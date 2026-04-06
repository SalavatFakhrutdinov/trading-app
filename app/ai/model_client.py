"""Async model client abstraction for the advisory AI layer."""

from __future__ import annotations

import asyncio
from typing import Any, Protocol


class ModelClientError(Exception):
    """Raised when model generation fails."""


class BaseModelClient(Protocol):
    async def generate(self, payload: dict[str, Any], *, timeout_seconds: float) -> str | dict[str, Any]: ...


class MockModelClient:
    """Offline fake model client for tests and local execution."""

    def __init__(self, response: str | dict[str, Any], *, delay_seconds: float = 0.0) -> None:
        self._response = response
        self._delay_seconds = delay_seconds

    async def generate(self, payload: dict[str, Any], *, timeout_seconds: float) -> str | dict[str, Any]:
        del payload
        try:
            return await asyncio.wait_for(self._respond(), timeout=timeout_seconds)
        except TimeoutError as exc:
            raise ModelClientError("Model client timed out") from exc

    async def _respond(self) -> str | dict[str, Any]:
        if self._delay_seconds > 0:
            await asyncio.sleep(self._delay_seconds)
        return self._response


class FailingModelClient:
    """Offline client that simulates provider failure."""

    async def generate(self, payload: dict[str, Any], *, timeout_seconds: float) -> str | dict[str, Any]:
        del payload, timeout_seconds
        raise ModelClientError("Model client failure")
