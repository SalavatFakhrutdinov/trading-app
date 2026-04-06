"""Canonical execution order and position models."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.domain.enums import OrderSide, OrderType, PositionSide


class Order(BaseModel):
    model_config = ConfigDict(extra="forbid")

    symbol: str
    side: OrderSide
    type: OrderType
    quantity: float = Field(gt=0)
    price: float | None = Field(default=None, gt=0)
    stop_loss: float | None = Field(default=None, gt=0)
    take_profit: float | None = Field(default=None, gt=0)
    timestamp: datetime

    @model_validator(mode="after")
    def validate_price_requirements(self) -> "Order":
        if self.type in {OrderType.LIMIT, OrderType.STOP_LIMIT} and self.price is None:
            raise ValueError("price is required for limit-style orders")
        return self


class Position(BaseModel):
    model_config = ConfigDict(extra="forbid")

    symbol: str
    side: PositionSide
    entry_price: float = Field(gt=0)
    quantity: float = Field(gt=0)
    stop_loss: float | None = Field(default=None, gt=0)
    take_profit: float | None = Field(default=None, gt=0)
    unrealized_pnl: float = 0.0
    opened_at: datetime
