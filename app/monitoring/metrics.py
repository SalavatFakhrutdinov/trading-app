"""Lightweight in-process monitoring metrics.

Metrics in this module are intentionally in-memory only. They expose current
observability state for the active process and are not durable storage,
historical archives, or replacements for artifacts/storage.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class MetricsSnapshot:
    counters: dict[str, int]
    stop_reasons: dict[str, int]


class MetricsCollector:
    """Deterministic in-memory metrics collector for pipeline observability.

    This collector keeps only current-process counters/summaries. It does not
    write files, persist history, or accumulate long-term time-series data.
    """

    def __init__(self) -> None:
        self._counters: Counter[str] = Counter()
        self._stop_reasons: Counter[str] = Counter()

    def increment(self, name: str, amount: int = 1) -> None:
        self._counters[name] += amount

    def increment_stop_reason(self, reason: str | None) -> None:
        if reason:
            self._stop_reasons[reason] += 1

    def get(self, name: str) -> int:
        return self._counters[name]

    def reset(self) -> None:
        """Clear current-process metrics state without affecting durable records."""

        self._counters.clear()
        self._stop_reasons.clear()

    def snapshot(self) -> MetricsSnapshot:
        """Return a copy of current metrics state, not a historical time-series view."""

        return MetricsSnapshot(
            counters=dict(self._counters),
            stop_reasons=dict(self._stop_reasons),
        )
