"""Canonical market context models."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.domain.enums import (
    LevelType,
    RetestType,
    ScenarioType,
    Trend,
    VolatilityRegime,
)


class DomainModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class OrderflowSnapshot(DomainModel):
    best_bid: float | None = Field(default=None, gt=0)
    best_ask: float | None = Field(default=None, gt=0)
    bid_depth: float = Field(ge=0)
    ask_depth: float = Field(ge=0)
    imbalance: float | None = None
    delta: float | None = None
    cumulative_volume_delta: float | None = None
    liquidation_buy_volume: float | None = Field(default=None, ge=0)
    liquidation_sell_volume: float | None = Field(default=None, ge=0)
    metadata: dict[str, float] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_spread(self) -> "OrderflowSnapshot":
        if self.best_bid is not None and self.best_ask is not None and self.best_bid > self.best_ask:
            raise ValueError("best_bid cannot be greater than best_ask")
        return self


class LevelContext(DomainModel):
    level_price: float = Field(gt=0)
    timeframe: str
    level_type: LevelType
    strength_score: float = Field(ge=0)
    zone_width_pct: float | None = Field(default=None, ge=0)
    reaction_count: int | None = Field(default=None, ge=0)
    last_touch_at: datetime | None = None
    days_since_touch: int | None = Field(default=None, ge=0)
    retest_type: RetestType = RetestType.NONE
    is_extremum_level: bool = False


class ScenarioContext(DomainModel):
    scenario: ScenarioType
    impulse_confirmed: bool
    accumulation_confirmed: bool
    room_to_target_pct: float = Field(ge=0)
    local_trend_aligned: bool
    global_trend_aligned: bool


class MarketState(DomainModel):
    timestamp: datetime
    symbol: str
    timeframe: str
    open: float = Field(gt=0)
    high: float = Field(gt=0)
    low: float = Field(gt=0)
    close: float = Field(gt=0)
    volume: float = Field(ge=0)
    bid: float | None = Field(default=None, gt=0)
    ask: float | None = Field(default=None, gt=0)
    indicators: dict[str, float] = Field(default_factory=dict)
    features: dict[str, float] = Field(default_factory=dict)
    trend: Trend | None = None
    volatility_regime: VolatilityRegime | None = None
    volume_profile: dict[str, float] = Field(default_factory=dict)
    orderflow: dict[str, float] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_ohlcv(self) -> "MarketState":
        if self.high < self.low:
            raise ValueError("high must be greater than or equal to low")
        if not self.low <= self.open <= self.high:
            raise ValueError("open must be between low and high")
        if not self.low <= self.close <= self.high:
            raise ValueError("close must be between low and high")
        if self.bid is not None and self.ask is not None and self.bid > self.ask:
            raise ValueError("bid cannot be greater than ask")
        return self
