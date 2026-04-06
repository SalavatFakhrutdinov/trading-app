"""Canonical advisory AI decision model.

The strategy layer already determines trade direction. The AI layer is strictly
advisory and may only approve, adjust, or reject an existing strategy setup.
"""

# NOTE:
# AI decisions are advisory.
# Strategy defines direction.
# AI only APPROVES / ADJUSTS / REJECTS setups.

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.domain.enums import AIAction


class AIDecision(BaseModel):
    """Advisory AI output for an existing strategy-generated setup."""

    model_config = ConfigDict(extra="forbid")

    action: AIAction
    confidence: float = Field(ge=0, le=1)
    adjusted_entry: float | None = Field(default=None, gt=0)
    adjusted_sl: float | None = Field(default=None, gt=0)
    adjusted_tp: float | None = Field(default=None, gt=0)
    reasoning: str = Field(min_length=1)
    setup_score: float | None = Field(default=None, ge=0, le=1)
    reject_reason: str | None = None

    @model_validator(mode="after")
    def validate_action_payload(self) -> "AIDecision":
        has_adjustments = any(
            value is not None
            for value in (self.adjusted_entry, self.adjusted_sl, self.adjusted_tp)
        )
        has_reject_reason = bool(self.reject_reason and self.reject_reason.strip())

        if self.action is AIAction.REJECT:
            if not has_reject_reason:
                raise ValueError("reject_reason is required when action is reject")
            if has_adjustments:
                raise ValueError("reject decisions cannot include adjusted price levels")
        else:
            if self.reject_reason is not None:
                raise ValueError("reject_reason is only allowed when action is reject")

        if self.action is AIAction.ADJUST and not has_adjustments:
            raise ValueError("adjust decisions must include at least one adjusted price level")

        if self.action is AIAction.APPROVE and has_adjustments:
            raise ValueError("approve decisions cannot include adjusted price levels")

        return self
