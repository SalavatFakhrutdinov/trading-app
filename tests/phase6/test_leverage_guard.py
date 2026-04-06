from __future__ import annotations

from app.risk.leverage_guard import validate_leverage


def test_leverage_guard_passes_and_fails() -> None:
    valid = validate_leverage(notional=500, equity=100, leverage_max=10)
    invalid = validate_leverage(notional=1500, equity=100, leverage_max=10)
    assert valid.valid is True
    assert invalid.valid is False
    assert invalid.rejection_reason == "leverage_above_cap"
