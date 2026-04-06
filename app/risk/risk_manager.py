"""Main deterministic risk gatekeeper."""

from __future__ import annotations

from dataclasses import dataclass

from app.core.config import AppConfig
from app.domain.decision import AIDecision
from app.domain.enums import AIAction, PositionSide, SignalDirection
from app.domain.market import MarketState
from app.domain.risk import Portfolio
from app.domain.signal import Signal
from app.risk.capital_allocator import CapitalAllocation, allocate_capital
from app.risk.leverage_guard import LeverageCheck
from app.risk.position_sizer import PositionSizeResult, size_position
from app.strategies.entry.rr_validator import RRValidationResult, validate_rr


@dataclass(frozen=True, slots=True)
class RiskDecision:
    approved: bool
    rejection_reason: str | None
    signal: Signal
    ai_decision: AIDecision
    capital_allocation: CapitalAllocation | None = None
    quantity: float | None = None
    position_notional: float | None = None
    max_loss_per_trade: float | None = None
    leverage_check: LeverageCheck | None = None
    rr_validation: RRValidationResult | None = None
    adjusted_entry: float | None = None
    adjusted_sl: float | None = None
    adjusted_tp: float | None = None


class RiskManager:
    """Mandatory deterministic risk gate after strategy and AI."""

    def __init__(self, config: AppConfig) -> None:
        self._config = config

    def assess(
        self,
        *,
        signal: Signal,
        ai_decision: AIDecision,
        portfolio: Portfolio,
        market: MarketState | None = None,
    ) -> RiskDecision:
        del market
        if signal.direction is SignalDirection.FLAT:
            return self._reject(signal, ai_decision, "flat_signal")
        if ai_decision.action is AIAction.REJECT:
            return self._reject(signal, ai_decision, ai_decision.reject_reason or "ai_rejected")
        if len(portfolio.open_positions) >= self._config.risk.max_open_positions:
            return self._reject(signal, ai_decision, "max_open_positions_reached")

        final_entry = ai_decision.adjusted_entry or signal.entry_price
        final_sl = ai_decision.adjusted_sl or signal.stop_loss
        final_tp = ai_decision.adjusted_tp or signal.take_profit
        if final_sl is None or final_entry is None or final_tp is None:
            return self._reject(signal, ai_decision, "missing_price_levels")

        rr_validation = validate_rr(
            direction=signal.direction,
            entry_price=final_entry,
            stop_loss=final_sl,
            take_profit=final_tp,
            min_rr=self._config.risk.min_rr,
        )
        if not rr_validation.is_valid:
            return self._reject(
                signal,
                ai_decision,
                rr_validation.rejection_reason or "rr_invalid",
                rr_validation=rr_validation,
            )

        capital = allocate_capital(
            equity=portfolio.equity,
            position_notional_pct=self._config.risk.position_notional_pct,
            risk_pct_of_position=self._config.risk.risk_pct_of_position,
        )
        size = size_position(
            equity=portfolio.equity,
            entry_price=final_entry,
            stop_loss=final_sl,
            position_notional_cap=capital.position_notional,
            max_loss_per_trade=capital.max_loss_per_trade,
            leverage_max=self._config.risk.leverage_max,
        )
        if not size.valid:
            return self._reject(
                signal,
                ai_decision,
                size.rejection_reason or "size_invalid",
                capital_allocation=capital,
                leverage_check=size.leverage_check,
                rr_validation=rr_validation,
            )

        return RiskDecision(
            approved=True,
            rejection_reason=None,
            signal=signal,
            ai_decision=ai_decision,
            capital_allocation=capital,
            quantity=size.quantity,
            position_notional=size.notional_used,
            max_loss_per_trade=capital.max_loss_per_trade,
            leverage_check=size.leverage_check,
            rr_validation=rr_validation,
            adjusted_entry=final_entry,
            adjusted_sl=final_sl,
            adjusted_tp=final_tp,
        )

    def _reject(
        self,
        signal: Signal,
        ai_decision: AIDecision,
        reason: str,
        *,
        capital_allocation: CapitalAllocation | None = None,
        leverage_check: LeverageCheck | None = None,
        rr_validation: RRValidationResult | None = None,
    ) -> RiskDecision:
        return RiskDecision(
            approved=False,
            rejection_reason=reason,
            signal=signal,
            ai_decision=ai_decision,
            capital_allocation=capital_allocation,
            leverage_check=leverage_check,
            rr_validation=rr_validation,
        )
