"""Shared enums used by canonical domain models."""

from __future__ import annotations

from enum import Enum


class SignalDirection(str, Enum):
    LONG = "long"
    SHORT = "short"
    FLAT = "flat"


class AIAction(str, Enum):
    APPROVE = "approve"
    REJECT = "reject"
    ADJUST = "adjust"


class OrderSide(str, Enum):
    BUY = "buy"
    SELL = "sell"


class OrderType(str, Enum):
    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"
    STOP_MARKET = "stop_market"
    STOP_LIMIT = "stop_limit"


class PositionSide(str, Enum):
    LONG = "long"
    SHORT = "short"


class LevelType(str, Enum):
    SUPPORT = "support"
    RESISTANCE = "resistance"
    SUPPLY = "supply"
    DEMAND = "demand"


class RetestType(str, Enum):
    NONE = "none"
    FIRST_TOUCH = "first_touch"
    RETEST = "retest"
    FALSE_BREAKOUT = "false_breakout"


class ScenarioType(str, Enum):
    BREAKOUT = "breakout"
    FALSE_BREAKOUT = "false_breakout"
    ACCUMULATION = "accumulation"
    TREND_CONTINUATION = "trend_continuation"
    REVERSAL = "reversal"
    RANGE_REJECTION = "range_rejection"


class Trend(str, Enum):
    BULLISH = "bullish"
    BEARISH = "bearish"
    SIDEWAYS = "sideways"


class VolatilityRegime(str, Enum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    EXTREME = "extreme"
