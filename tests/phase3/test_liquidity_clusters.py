from __future__ import annotations

from app.features.orderflow.liquidity_clusters import detect_liquidity_clusters


def test_liquidity_clusters_detects_nearest_above_and_below() -> None:
    summary = detect_liquidity_clusters(
        current_price=100.0,
        bid_levels=[(99.5, 20_000.0), (99.0, 80_000.0)],
        ask_levels=[(100.5, 70_000.0), (101.0, 40_000.0)],
        min_size=50_000.0,
    )
    assert len(summary.clusters) == 2
    assert summary.nearest_below is not None
    assert summary.nearest_below.price == 99.0
    assert summary.nearest_above is not None
    assert summary.nearest_above.price == 100.5
