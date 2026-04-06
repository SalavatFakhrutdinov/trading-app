"""Delta estimation from normalized trades."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class DeltaMetrics:
    buy_volume: float
    sell_volume: float
    net_delta: float
    cumulative_volume_delta: float


def estimate_delta(
    trades: Sequence[Mapping[str, Any]],
    *,
    starting_cumulative_delta: float = 0.0,
) -> DeltaMetrics:
    buy_volume = 0.0
    sell_volume = 0.0
    cumulative = starting_cumulative_delta

    for trade in trades:
        side = str(trade.get("side", "")).lower()
        size = float(trade.get("size", 0.0))
        if side == "buy":
            buy_volume += size
            cumulative += size
        elif side == "sell":
            sell_volume += size
            cumulative -= size

    net_delta = buy_volume - sell_volume
    return DeltaMetrics(
        buy_volume=buy_volume,
        sell_volume=sell_volume,
        net_delta=net_delta,
        cumulative_volume_delta=cumulative,
    )
