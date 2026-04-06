from __future__ import annotations

from app.domain.enums import PositionSide
from app.risk.trailing_stop import evaluate_trailing_stop


def test_trailing_stop_requires_breakeven_and_updates_conservatively() -> None:
    inactive = evaluate_trailing_stop(
        side=PositionSide.LONG,
        entry_price=100,
        current_price=110,
        current_stop_loss=100,
        breakeven_active=False,
        initial_stop_loss=95,
    )
    active_long = evaluate_trailing_stop(
        side=PositionSide.LONG,
        entry_price=100,
        current_price=112,
        current_stop_loss=100,
        breakeven_active=True,
        initial_stop_loss=95,
    )
    active_short = evaluate_trailing_stop(
        side=PositionSide.SHORT,
        entry_price=100,
        current_price=88,
        current_stop_loss=100,
        breakeven_active=True,
        initial_stop_loss=105,
    )
    assert inactive.active is False
    assert active_long.adjusted_stop_loss == 107
    assert active_short.adjusted_stop_loss == 93
