"""Canonical trade record model."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.domain.decision import AIDecision
from app.domain.enums import PositionSide
from app.domain.market import MarketState
from app.domain.signal import Signal


class Trade(BaseModel):
    model_config = ConfigDict(extra="forbid")

    symbol: str
    entry_price: float = Field(gt=0)
    exit_price: float = Field(gt=0)
    quantity: float = Field(gt=0)
    side: PositionSide
    pnl: float
    pnl_percent: float
    opened_at: datetime
    closed_at: datetime
    signal: Signal
    ai_decision: AIDecision
    market_snapshot: MarketState

    @model_validator(mode="after")
    def validate_timestamps(self) -> "Trade":
        if self.closed_at < self.opened_at:
            raise ValueError("closed_at cannot be earlier than opened_at")
        return self
