from __future__ import annotations

from app.features.orderflow.delta_estimator import estimate_delta


def test_delta_estimator_computes_net_and_cumulative_delta() -> None:
    metrics = estimate_delta(
        [
            {"side": "buy", "size": 3.0},
            {"side": "sell", "size": 1.0},
            {"side": "buy", "size": 2.0},
        ],
        starting_cumulative_delta=5.0,
    )
    assert metrics.buy_volume == 5.0
    assert metrics.sell_volume == 1.0
    assert metrics.net_delta == 4.0
    assert metrics.cumulative_volume_delta == 9.0
