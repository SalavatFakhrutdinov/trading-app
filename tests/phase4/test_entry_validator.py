from __future__ import annotations

from app.domain.enums import ScenarioType, SignalDirection
from app.strategies.entry.entry_validator import validate_entry
from app.strategies.entry.rr_validator import RRValidationResult


def test_entry_validator_valid_and_invalid() -> None:
    valid = validate_entry(
        direction=SignalDirection.LONG,
        scenario=ScenarioType.BREAKOUT,
        entry_price=100,
        stop_loss=95,
        take_profit=115,
        rr_validation=RRValidationResult(True, 3.0, True, 5, 15, 15, None, ["rr_valid"]),
    )
    invalid = validate_entry(
        direction=SignalDirection.LONG,
        scenario=ScenarioType.BREAKOUT,
        entry_price=100,
        stop_loss=99,
        take_profit=101,
        rr_validation=RRValidationResult(False, 1.0, False, 1, 1, 1, "rr_below_minimum", ["raw_rr_invalid"]),
    )
    assert valid.valid is True
    assert invalid.valid is False
