"""Lightweight pipeline tracing/status objects.

Traces here are lightweight observability summaries of recent pipeline passes.
They are not authoritative event journals, replay sources, or substitutes for
artifacts/storage history.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class PipelineTrace:
    run_id: str
    symbol: str | None
    started_at: datetime
    finished_at: datetime
    stages_entered: list[str]
    stopped_stage: str | None
    stop_reason: str | None
    outcome: str


class TraceStore:
    """Bounded in-memory store for recent pipeline traces only.

    This store intentionally keeps short-lived observability context rather than
    durable event history.
    """

    def __init__(self, max_size: int = 100) -> None:
        self._traces: deque[PipelineTrace] = deque(maxlen=max_size)

    def add(self, trace: PipelineTrace) -> None:
        self._traces.append(trace)

    def recent(self) -> list[PipelineTrace]:
        """Return a copy of recent traces for observability reads only."""

        return list(self._traces)
