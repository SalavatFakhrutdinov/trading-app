"""Capital allocation based on the project's canonical risk model."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class CapitalAllocation:
    equity_snapshot: float
    position_notional: float
    max_loss_per_trade: float


def allocate_capital(
    *,
    equity: float,
    position_notional_pct: float,
    risk_pct_of_position: float,
) -> CapitalAllocation:
    position_notional = equity * position_notional_pct
    max_loss_per_trade = position_notional * risk_pct_of_position
    return CapitalAllocation(
        equity_snapshot=equity,
        position_notional=position_notional,
        max_loss_per_trade=max_loss_per_trade,
    )
