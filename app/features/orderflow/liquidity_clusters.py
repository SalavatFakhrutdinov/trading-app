"""Liquidity cluster detection from normalized orderbook levels."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class LiquidityCluster:
    price: float
    size: float
    side: str
    distance_from_price_pct: float


@dataclass(frozen=True, slots=True)
class LiquidityClusterSummary:
    clusters: tuple[LiquidityCluster, ...]
    nearest_above: LiquidityCluster | None
    nearest_below: LiquidityCluster | None


def detect_liquidity_clusters(
    *,
    current_price: float,
    bid_levels: Sequence[tuple[float, float]],
    ask_levels: Sequence[tuple[float, float]],
    min_size: float,
) -> LiquidityClusterSummary:
    if current_price <= 0:
        raise ValueError("current_price must be positive")
    if min_size <= 0:
        raise ValueError("min_size must be positive")

    clusters: list[LiquidityCluster] = []
    for price, size in bid_levels:
        if size < min_size:
            continue
        clusters.append(
            LiquidityCluster(
                price=price,
                size=size,
                side="bid",
                distance_from_price_pct=abs(price - current_price) / current_price,
            )
        )
    for price, size in ask_levels:
        if size < min_size:
            continue
        clusters.append(
            LiquidityCluster(
                price=price,
                size=size,
                side="ask",
                distance_from_price_pct=abs(price - current_price) / current_price,
            )
        )

    clusters.sort(key=lambda cluster: (cluster.distance_from_price_pct, -cluster.size, cluster.price))
    above = [cluster for cluster in clusters if cluster.price > current_price]
    below = [cluster for cluster in clusters if cluster.price < current_price]
    nearest_above = min(above, key=lambda cluster: cluster.price, default=None)
    nearest_below = max(below, key=lambda cluster: cluster.price, default=None)
    return LiquidityClusterSummary(
        clusters=tuple(clusters),
        nearest_above=nearest_above,
        nearest_below=nearest_below,
    )
