"""Canonical strategy signal model."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.domain.enums import SignalDirection
from app.domain.market import LevelContext, ScenarioContext


class Signal(BaseModel):
    model_config = ConfigDict(extra="forbid")

    symbol: str
    timestamp: datetime
    direction: SignalDirection
    strength: float = Field(ge=0, le=1)
    entry_price: float = Field(gt=0)
    stop_loss: float = Field(gt=0)
    take_profit: float = Field(gt=0)
    metadata: dict[str, Any] = Field(default_factory=dict)
    level_context: LevelContext | None = None
    scenario_context: ScenarioContext | None = None
    setup_tags: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_price_levels(self) -> "Signal":
        if self.direction is SignalDirection.FLAT:
            if not (
                self.entry_price == self.stop_loss == self.take_profit
            ):
                raise ValueError("flat signals require entry_price == stop_loss == take_profit")
        elif self.direction is SignalDirection.LONG:
            if not self.stop_loss < self.entry_price < self.take_profit:
                raise ValueError("long signals require stop_loss < entry_price < take_profit")
        else:
            if not self.take_profit < self.entry_price < self.stop_loss:
                raise ValueError("short signals require take_profit < entry_price < stop_loss")
        return self
