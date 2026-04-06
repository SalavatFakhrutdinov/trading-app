from __future__ import annotations

from app.risk.position_sizer import size_position


def test_position_sizer_valid_and_invalid_cases() -> None:
    valid = size_position(
        equity=10_000,
        entry_price=100,
        stop_loss=95,
        position_notional_cap=200,
        max_loss_per_trade=20,
        leverage_max=10,
    )
    invalid = size_position(
        equity=10_000,
        entry_price=100,
        stop_loss=100,
        position_notional_cap=200,
        max_loss_per_trade=20,
        leverage_max=10,
    )
    assert valid.valid is True
    assert valid.quantity == 2.0
    assert valid.max_loss_at_stop <= 20.0
    assert invalid.valid is False
    assert invalid.rejection_reason == "stop_distance_invalid"
