from __future__ import annotations

import asyncio

import pytest

from app.core import retry as retry_module
from app.core.retry import RetryPolicy, retry_async, retry_sync


def test_retry_sync_retries_on_transient_failure_and_stops_after_success() -> None:
    attempts = {"count": 0}

    def flaky() -> str:
        attempts["count"] += 1
        if attempts["count"] < 3:
            raise ValueError("transient")
        return "ok"

    result = retry_sync(
        flaky,
        policy=RetryPolicy(max_attempts=4, initial_delay=0, max_delay=0),
    )

    assert result == "ok"
    assert attempts["count"] == 3


async def test_retry_async_raises_after_max_attempts() -> None:
    attempts = {"count": 0}

    async def always_fails() -> None:
        attempts["count"] += 1
        raise RuntimeError("still failing")

    with pytest.raises(RuntimeError):
        await retry_async(
            always_fails,
            policy=RetryPolicy(max_attempts=3, initial_delay=0, max_delay=0),
        )

    assert attempts["count"] == 3


async def test_retry_async_retries_with_async_sleep_and_returns_value(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    attempts = {"count": 0}
    sleep_calls: list[float] = []

    async def fake_sleep(delay: float) -> None:
        sleep_calls.append(delay)

    async def flaky() -> str:
        attempts["count"] += 1
        if attempts["count"] < 3:
            raise ValueError("transient")
        return "ok"

    monkeypatch.setattr(retry_module.asyncio, "sleep", fake_sleep)

    result = await retry_async(
        flaky,
        policy=RetryPolicy(
            max_attempts=4,
            initial_delay=0.1,
            max_delay=1.0,
            backoff_factor=2.0,
            retry_exceptions=(ValueError,),
        ),
    )

    assert result == "ok"
    assert attempts["count"] == 3
    assert sleep_calls == [0.1, 0.2]


async def test_retry_async_does_not_swallow_cancellation() -> None:
    async def cancelled() -> None:
        raise asyncio.CancelledError()

    with pytest.raises(asyncio.CancelledError):
        await retry_async(
            cancelled,
            policy=RetryPolicy(max_attempts=3, initial_delay=0, max_delay=0),
        )
