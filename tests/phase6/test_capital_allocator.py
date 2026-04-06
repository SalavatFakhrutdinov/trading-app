from __future__ import annotations

from app.risk.capital_allocator import allocate_capital


def test_capital_allocator_uses_canonical_formulas() -> None:
    allocation = allocate_capital(equity=10_000, position_notional_pct=0.02, risk_pct_of_position=0.10)
    assert allocation.position_notional == 200.0
    assert allocation.max_loss_per_trade == 20.0
