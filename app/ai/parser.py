"""Strict parsing of advisory AI model output into canonical AIDecision.

Official external and internal semantics are advisory: APPROVE, ADJUST, REJECT.
Legacy BUY/SELL/HOLD aliases are accepted only for backward compatibility.
"""

from __future__ import annotations

import json
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.domain.decision import AIDecision
from app.domain.enums import AIAction, SignalDirection
from app.domain.signal import Signal


class _RawAIOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: str
    confidence: float = Field(ge=0, le=1)
    reasoning: str = Field(min_length=1)
    adjusted_entry: float | None = Field(default=None, gt=0)
    adjusted_sl: float | None = Field(default=None, gt=0)
    adjusted_tp: float | None = Field(default=None, gt=0)
    setup_score: float | None = Field(default=None, ge=0, le=1)
    reject_reason: str | None = None


def parse_ai_output(
    raw_response: str | dict[str, Any],
    *,
    signal: Signal,
    confidence_threshold: float,
) -> AIDecision:
    try:
        payload = raw_response if isinstance(raw_response, dict) else json.loads(raw_response)
        parsed = _RawAIOutput.model_validate(payload)
    except (json.JSONDecodeError, ValidationError, TypeError):
        return safe_hold_decision("AI output parsing failed", reject_reason="parse_failure")

    action = _normalize_action(parsed.action.upper(), signal.direction)
    if parsed.confidence < confidence_threshold:
        return safe_hold_decision(
            f"Confidence {parsed.confidence:.2f} below threshold",
            reject_reason="low_confidence",
            confidence=parsed.confidence,
            setup_score=parsed.setup_score,
        )

    if action == "REJECT":
        return safe_hold_decision(
            parsed.reasoning,
            reject_reason=parsed.reject_reason or "model_hold",
            confidence=parsed.confidence,
            setup_score=parsed.setup_score,
        )

    if signal.direction is SignalDirection.FLAT:
        return safe_hold_decision(
            "AI decision ignored because strategy signal is flat",
            reject_reason="flat_signal",
            confidence=parsed.confidence,
            setup_score=parsed.setup_score,
        )

    if action == "ADJUST":
        try:
            return AIDecision(
                action=AIAction.ADJUST,
                confidence=parsed.confidence,
                adjusted_entry=parsed.adjusted_entry or signal.entry_price,
                adjusted_sl=parsed.adjusted_sl or signal.stop_loss,
                adjusted_tp=parsed.adjusted_tp or signal.take_profit,
                reasoning=parsed.reasoning,
                setup_score=parsed.setup_score,
            )
        except ValidationError:
            return safe_hold_decision("AI output failed canonical validation", reject_reason="invalid_output")

    if action != "APPROVE":
        return safe_hold_decision(
            "Unsupported advisory action from model",
            reject_reason="unsupported_action",
            confidence=parsed.confidence,
            setup_score=parsed.setup_score,
        )

    if not _approve_matches_signal(signal.direction):
        return safe_hold_decision(
            "AI approve ignored because strategy signal is not actionable",
            reject_reason="direction_mismatch",
            confidence=parsed.confidence,
            setup_score=parsed.setup_score,
        )
    try:
        return AIDecision(
            action=AIAction.APPROVE,
            confidence=parsed.confidence,
            reasoning=parsed.reasoning,
            setup_score=parsed.setup_score,
        )
    except ValidationError:
        return safe_hold_decision("AI output failed canonical validation", reject_reason="invalid_output")


def safe_hold_decision(
    reasoning: str,
    *,
    reject_reason: str,
    confidence: float = 0.0,
    setup_score: float | None = None,
) -> AIDecision:
    return AIDecision(
        action=AIAction.REJECT,
        confidence=max(0.0, min(confidence, 1.0)),
        reasoning=reasoning,
        setup_score=setup_score,
        reject_reason=reject_reason,
    )


def _normalize_action(action: str, direction: SignalDirection) -> str:
    if action == "BUY":
        return "APPROVE" if direction is SignalDirection.LONG else "UNSUPPORTED"
    if action == "SELL":
        return "APPROVE" if direction is SignalDirection.SHORT else "UNSUPPORTED"
    if action == "HOLD":
        return "REJECT"
    return action


def _approve_matches_signal(direction: SignalDirection) -> bool:
    return direction in {SignalDirection.LONG, SignalDirection.SHORT}
