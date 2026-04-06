"""Reusable retry utilities with exponential backoff."""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass
from typing import Awaitable, Callable, ParamSpec, TypeVar

P = ParamSpec("P")
R = TypeVar("R")


@dataclass(frozen=True, slots=True)
class RetryPolicy:
    max_attempts: int = 3
    initial_delay: float = 0.25
    max_delay: float = 5.0
    backoff_factor: float = 2.0
    retry_exceptions: tuple[type[BaseException], ...] = (Exception,)

    def __post_init__(self) -> None:
        if self.max_attempts < 1:
            raise ValueError("max_attempts must be at least 1")
        if self.initial_delay < 0:
            raise ValueError("initial_delay must be non-negative")
        if self.max_delay < 0:
            raise ValueError("max_delay must be non-negative")
        if self.backoff_factor < 1:
            raise ValueError("backoff_factor must be at least 1")


def _next_delay(policy: RetryPolicy, attempt: int) -> float:
    delay = policy.initial_delay * (policy.backoff_factor ** max(attempt - 1, 0))
    return min(delay, policy.max_delay)


def retry_sync(
    func: Callable[P, R],
    *args: P.args,
    policy: RetryPolicy | None = None,
    **kwargs: P.kwargs,
) -> R:
    active_policy = policy or RetryPolicy()
    for attempt in range(1, active_policy.max_attempts + 1):
        try:
            return func(*args, **kwargs)
        except active_policy.retry_exceptions:
            if attempt >= active_policy.max_attempts:
                raise
            time.sleep(_next_delay(active_policy, attempt))

    raise RuntimeError("retry_sync reached an impossible state")


async def retry_async(
    func: Callable[P, Awaitable[R]],
    *args: P.args,
    policy: RetryPolicy | None = None,
    **kwargs: P.kwargs,
) -> R:
    active_policy = policy or RetryPolicy()
    for attempt in range(1, active_policy.max_attempts + 1):
        try:
            return await func(*args, **kwargs)
        except active_policy.retry_exceptions:
            if attempt >= active_policy.max_attempts:
                raise
            await asyncio.sleep(_next_delay(active_policy, attempt))

    raise RuntimeError("retry_async reached an impossible state")
