"""Final structural validation before signal creation."""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.enums import ScenarioType, SignalDirection

from .rr_validator import RRValidationResult


@dataclass(frozen=True, slots=True)
class EntryValidationResult:
    valid: bool
    reasons: list[str]


def validate_entry(
    *,
    direction: SignalDirection,
    scenario: ScenarioType,
    entry_price: float | None,
    stop_loss: float | None,
    take_profit: float | None,
    rr_validation: RRValidationResult,
) -> EntryValidationResult:
    reasons: list[str] = []
    if direction is SignalDirection.FLAT:
        reasons.append("flat_direction")
    if entry_price is None or stop_loss is None or take_profit is None:
        reasons.append("missing_prices")
    if scenario is ScenarioType.BREAKOUT and direction is None:
        reasons.append("missing_breakout_direction")
    if not rr_validation.is_valid:
        reasons.append(rr_validation.rejection_reason or "rr_invalid")
    if (
        direction is SignalDirection.LONG
        and not (stop_loss < entry_price < take_profit)
    ):
        reasons.append("long_price_structure_invalid")
    if (
        direction is SignalDirection.SHORT
        and not (take_profit < entry_price < stop_loss)
    ):
        reasons.append("short_price_structure_invalid")
    return EntryValidationResult(not reasons, reasons)
