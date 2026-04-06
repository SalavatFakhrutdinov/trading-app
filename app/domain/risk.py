"""Canonical portfolio risk model."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from app.domain.order import Position


class Portfolio(BaseModel):
    model_config = ConfigDict(extra="forbid")

    balance: float = Field(ge=0)
    equity: float = Field(ge=0)
    open_positions: list[Position] = Field(default_factory=list)
    max_drawdown: float = Field(ge=0)
