"""Tape analytics from normalized trades."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from .delta_estimator import estimate_delta


@dataclass(frozen=True, slots=True)
class TapeMetrics:
    trade_count: int
    total_notional: float
    large_trade_count: int
    largest_trade_notional: float
    aggressive_buy_ratio: float
    aggressive_sell_ratio: float
    burst_detected: bool
    burst_trade_count: int
    burst_notional: float


def analyze_tape(
    trades: Sequence[Mapping[str, Any]],
    *,
    large_trade_threshold_notional: float,
    burst_trade_count: int,
    burst_volume_threshold: float,
    burst_window: timedelta = timedelta(seconds=30),
) -> TapeMetrics:
    if large_trade_threshold_notional <= 0:
        raise ValueError("large_trade_threshold_notional must be positive")
    if burst_trade_count < 1:
        raise ValueError("burst_trade_count must be at least 1")
    if burst_volume_threshold <= 0:
        raise ValueError("burst_volume_threshold must be positive")

    if not trades:
        return TapeMetrics(0, 0.0, 0, 0.0, 0.0, 0.0, False, 0, 0.0)

    delta = estimate_delta(trades)
    notionals = [float(trade.get("notional", float(trade.get("price", 0.0)) * float(trade.get("size", 0.0)))) for trade in trades]
    total_notional = sum(notionals)
    largest_trade_notional = max(notionals, default=0.0)
    large_trade_count = sum(1 for notional in notionals if notional >= large_trade_threshold_notional)
    total_volume = delta.buy_volume + delta.sell_volume
    aggressive_buy_ratio = (delta.buy_volume / total_volume) if total_volume > 0 else 0.0
    aggressive_sell_ratio = (delta.sell_volume / total_volume) if total_volume > 0 else 0.0

    last_timestamp = _coerce_timestamp(trades[-1].get("timestamp"))
    burst_candidates: list[Mapping[str, Any]] = []
    if last_timestamp is not None:
        cutoff = last_timestamp - burst_window
        burst_candidates = [
            trade
            for trade in trades
            if (timestamp := _coerce_timestamp(trade.get("timestamp"))) is not None and timestamp >= cutoff
        ]

    burst_notional = sum(
        float(trade.get("notional", float(trade.get("price", 0.0)) * float(trade.get("size", 0.0))))
        for trade in burst_candidates
    )
    burst_detected = len(burst_candidates) >= burst_trade_count or burst_notional >= burst_volume_threshold
    return TapeMetrics(
        trade_count=len(trades),
        total_notional=total_notional,
        large_trade_count=large_trade_count,
        largest_trade_notional=largest_trade_notional,
        aggressive_buy_ratio=aggressive_buy_ratio,
        aggressive_sell_ratio=aggressive_sell_ratio,
        burst_detected=burst_detected,
        burst_trade_count=len(burst_candidates),
        burst_notional=burst_notional,
    )


def _coerce_timestamp(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        return value
    return None
