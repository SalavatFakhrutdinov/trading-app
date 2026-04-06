from __future__ import annotations

from app.domain.enums import PositionSide
from app.risk.breakeven_manager import evaluate_breakeven


def test_breakeven_manager_handles_long_and_short() -> None:
    long_wait = evaluate_breakeven(side=PositionSide.LONG, entry_price=100, current_price=105, initial_stop_loss=95, trigger_rr=2)
    long_move = evaluate_breakeven(side=PositionSide.LONG, entry_price=100, current_price=110, initial_stop_loss=95, trigger_rr=2)
    short_move = evaluate_breakeven(side=PositionSide.SHORT, entry_price=100, current_price=90, initial_stop_loss=105, trigger_rr=2)
    assert long_wait.activated is False
    assert long_move.activated is True and long_move.adjusted_stop_loss == 100
    assert short_move.activated is True and short_move.adjusted_stop_loss == 100
