from __future__ import annotations

from app.features.sma import price_vs_sma, simple_moving_average, sma_50, sma_200, sma_relationship


def test_simple_moving_average_handles_insufficient_data() -> None:
    assert simple_moving_average([1.0, 2.0], 3) is None


def test_simple_moving_average_and_helpers() -> None:
    values = [float(index) for index in range(1, 201)]
    assert simple_moving_average(values, 5) == 198.0
    assert sma_50(values) == sum(values[-50:]) / 50
    assert sma_200(values) == sum(values[-200:]) / 200


def test_price_vs_sma_and_relationship() -> None:
    assert price_vs_sma(110.0, 100.0) == 0.1
    assert sma_relationship(105.0, 100.0) == "bullish"
    assert sma_relationship(95.0, 100.0) == "bearish"
