from __future__ import annotations

from app.domain.enums import SignalDirection
from app.strategies.entry.rr_validator import validate_rr


def test_rr_validator_valid_and_invalid() -> None:
    valid = validate_rr(
        direction=SignalDirection.LONG,
        entry_price=100,
        stop_loss=95,
        take_profit=115,
        min_rr=3,
        structural_target_price=115,
    )
    structurally_invalid = validate_rr(
        direction=SignalDirection.LONG,
        entry_price=100,
        stop_loss=95,
        take_profit=120,
        min_rr=3,
        structural_target_price=112,
    )
    invalid = validate_rr(direction=SignalDirection.LONG, entry_price=100, stop_loss=98, take_profit=103, min_rr=3)
    assert valid.is_valid is True
    assert valid.raw_rr == 3.0
    assert structurally_invalid.is_valid is False
    assert structurally_invalid.structural_rr_valid is False
    assert structurally_invalid.rejection_reason == "insufficient_room_to_next_structural_level"
    assert invalid.is_valid is False
    assert invalid.rejection_reason == "rr_below_minimum"
