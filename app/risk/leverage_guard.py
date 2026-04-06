"""Leverage validation helpers."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class LeverageCheck:
    valid: bool
    effective_leverage: float
    leverage_max: float
    rejection_reason: str | None = None


def validate_leverage(
    *,
    notional: float,
    equity: float,
    leverage_max: float,
) -> LeverageCheck:
    if equity <= 0:
        return LeverageCheck(False, 0.0, leverage_max, "equity_non_positive")
    effective = notional / equity
    if effective > leverage_max:
        return LeverageCheck(False, effective, leverage_max, "leverage_above_cap")
    return LeverageCheck(True, effective, leverage_max, None)
