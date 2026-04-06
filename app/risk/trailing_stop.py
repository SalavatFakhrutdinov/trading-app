"""Conservative trailing stop recommendations."""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.enums import PositionSide


@dataclass(frozen=True, slots=True)
class TrailingStopDecision:
    active: bool
    adjusted_stop_loss: float | None
    trailing_distance: float | None


def evaluate_trailing_stop(
    *,
    side: PositionSide,
    entry_price: float,
    current_price: float,
    current_stop_loss: float,
    breakeven_active: bool,
    initial_stop_loss: float,
) -> TrailingStopDecision:
    if not breakeven_active:
        return TrailingStopDecision(False, None, None)

    initial_risk = abs(entry_price - initial_stop_loss)
    if initial_risk <= 0:
        return TrailingStopDecision(False, None, None)

    trailing_distance = initial_risk
    if side is PositionSide.LONG:
        recommended = max(current_stop_loss, current_price - trailing_distance)
        if recommended <= current_stop_loss:
            return TrailingStopDecision(True, None, trailing_distance)
    else:
        recommended = min(current_stop_loss, current_price + trailing_distance)
        if recommended >= current_stop_loss:
            return TrailingStopDecision(True, None, trailing_distance)

    return TrailingStopDecision(True, recommended, trailing_distance)
