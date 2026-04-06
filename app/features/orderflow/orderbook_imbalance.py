"""Orderbook imbalance calculations from normalized snapshots."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from app.domain.market import OrderflowSnapshot


@dataclass(frozen=True, slots=True)
class OrderBookImbalance:
    bid_depth: float
    ask_depth: float
    imbalance_ratio: float | None


def calculate_orderbook_imbalance(
    snapshot: OrderflowSnapshot,
    *,
    top_n: int | None = None,
    bid_levels: Sequence[tuple[float, float]] | None = None,
    ask_levels: Sequence[tuple[float, float]] | None = None,
) -> OrderBookImbalance:
    if top_n is not None and top_n < 1:
        raise ValueError("top_n must be at least 1")

    if top_n is not None and bid_levels is not None and ask_levels is not None:
        bid_depth = sum(size for _, size in bid_levels[:top_n])
        ask_depth = sum(size for _, size in ask_levels[:top_n])
    else:
        bid_depth = snapshot.bid_depth
        ask_depth = snapshot.ask_depth

    total = bid_depth + ask_depth
    imbalance_ratio = ((bid_depth - ask_depth) / total) if total > 0 else None
    return OrderBookImbalance(
        bid_depth=bid_depth,
        ask_depth=ask_depth,
        imbalance_ratio=imbalance_ratio,
    )
