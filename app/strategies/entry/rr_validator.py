"""Reward/risk validation utilities."""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.enums import SignalDirection


@dataclass(frozen=True, slots=True)
class RRValidationResult:
    is_valid: bool
    raw_rr: float | None
    structural_rr_valid: bool
    risk_distance: float
    reward_distance: float
    room_to_target_pct: float
    rejection_reason: str | None = None
    notes: list[str] | None = None

    @property
    def valid(self) -> bool:
        return self.is_valid

    @property
    def rr(self) -> float | None:
        return self.raw_rr


def validate_rr(
    *,
    direction: SignalDirection,
    entry_price: float,
    stop_loss: float,
    take_profit: float,
    min_rr: float,
    structural_target_price: float | None = None,
) -> RRValidationResult:
    if direction is SignalDirection.LONG:
        risk = entry_price - stop_loss
        reward = take_profit - entry_price
        structural_reward = (
            structural_target_price - entry_price
            if structural_target_price is not None
            else reward
        )
    else:
        risk = stop_loss - entry_price
        reward = entry_price - take_profit
        structural_reward = (
            entry_price - structural_target_price
            if structural_target_price is not None
            else reward
        )

    notes: list[str] = []
    if risk <= 0:
        return RRValidationResult(
            False,
            None,
            False,
            risk,
            reward,
            0.0,
            "stop_distance_invalid",
            ["invalid_risk_distance"],
        )
    if reward <= 0:
        return RRValidationResult(
            False,
            None,
            False,
            risk,
            reward,
            0.0,
            "take_profit_too_close",
            ["invalid_reward_distance"],
        )

    rr = reward / risk
    room_pct = (reward / entry_price * 100) if entry_price > 0 else 0.0
    structural_rr = (structural_reward / risk) if structural_reward > 0 else None
    structural_valid = structural_rr is not None and structural_rr >= min_rr
    if rr < min_rr:
        return RRValidationResult(
            False,
            rr,
            structural_valid,
            risk,
            reward,
            room_pct,
            "rr_below_minimum",
            ["raw_rr_invalid"],
        )
    if not structural_valid:
        notes.append("limited_room_to_structure")
        return RRValidationResult(
            False,
            rr,
            False,
            risk,
            reward,
            room_pct,
            "insufficient_room_to_next_structural_level",
            notes,
        )
    notes.append("rr_valid")
    return RRValidationResult(True, rr, True, risk, reward, room_pct, None, notes)
