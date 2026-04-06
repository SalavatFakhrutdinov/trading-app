from __future__ import annotations

from app.domain.market import OrderflowSnapshot
from app.features.orderflow.orderbook_imbalance import calculate_orderbook_imbalance


def test_orderbook_imbalance_uses_top_n_levels_when_available() -> None:
    snapshot = OrderflowSnapshot(best_bid=100.0, best_ask=101.0, bid_depth=50.0, ask_depth=30.0)
    imbalance = calculate_orderbook_imbalance(
        snapshot,
        top_n=2,
        bid_levels=[(100.0, 10.0), (99.0, 15.0), (98.0, 30.0)],
        ask_levels=[(101.0, 5.0), (102.0, 10.0), (103.0, 15.0)],
    )
    assert imbalance.bid_depth == 25.0
    assert imbalance.ask_depth == 15.0
    assert imbalance.imbalance_ratio == 0.25
