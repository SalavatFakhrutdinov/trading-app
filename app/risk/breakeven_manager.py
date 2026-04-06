"""Breakeven transition logic."""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.enums import PositionSide


@dataclass(frozen=True, slots=True)
class BreakevenDecision:
    activated: bool
    rr_achieved: float | None
    adjusted_stop_loss: float | None


def evaluate_breakeven(
    *,
    side: PositionSide,
    entry_price: float,
    current_price: float,
    initial_stop_loss: float,
    trigger_rr: float,
) -> BreakevenDecision:
    initial_risk = abs(entry_price - initial_stop_loss)
    if initial_risk <= 0:
        return BreakevenDecision(False, None, None)
    if side is PositionSide.LONG:
        reward = current_price - entry_price
    else:
        reward = entry_price - current_price
    rr_achieved = reward / initial_risk
    if rr_achieved >= trigger_rr:
        return BreakevenDecision(True, rr_achieved, entry_price)
    return BreakevenDecision(False, rr_achieved, None)
