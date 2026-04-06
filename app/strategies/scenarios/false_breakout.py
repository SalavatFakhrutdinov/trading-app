"""False breakout scenario evaluation."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import timedelta

from app.domain.enums import LevelType, ScenarioType, SignalDirection
from app.domain.market import LevelContext, MarketState, ScenarioContext

from . import ScenarioEvaluation
from .impulse import ImpulseAnalysis


def evaluate_false_breakout(
    *,
    level: LevelContext,
    candles: Sequence[MarketState],
    impulse: ImpulseAnalysis,
    window_min: int,
    window_max: int,
) -> ScenarioEvaluation:
    if len(candles) < 2:
        return _invalid()
    crossed_above = (
        any(candle.high > level.level_price for candle in candles[:-1])
        and candles[-1].close < level.level_price
        and level.level_type is LevelType.RESISTANCE
    )
    crossed_below = (
        any(candle.low < level.level_price for candle in candles[:-1])
        and candles[-1].close > level.level_price
        and level.level_type is LevelType.SUPPORT
    )
    direction = SignalDirection.SHORT if crossed_above else SignalDirection.LONG if crossed_below else None
    elapsed_minutes = _elapsed_minutes(candles)
    window_ok = elapsed_minutes is not None and window_min <= elapsed_minutes <= window_max
    valid = direction is not None and not impulse.is_valid and window_ok
    context = ScenarioContext(
        scenario=ScenarioType.FALSE_BREAKOUT,
        impulse_confirmed=impulse.is_valid,
        accumulation_confirmed=False,
        room_to_target_pct=1.0 if valid else 0.0,
        local_trend_aligned=False,
        global_trend_aligned=False,
    )
    score = 0.6 if valid else 0.0
    return ScenarioEvaluation(valid, direction, ScenarioType.FALSE_BREAKOUT, context, score, ["false_breakout"])


def _invalid() -> ScenarioEvaluation:
    context = ScenarioContext(
        scenario=ScenarioType.FALSE_BREAKOUT,
        impulse_confirmed=False,
        accumulation_confirmed=False,
        room_to_target_pct=0.0,
        local_trend_aligned=False,
        global_trend_aligned=False,
    )
    return ScenarioEvaluation(False, None, ScenarioType.FALSE_BREAKOUT, context, 0.0, [])


def _elapsed_minutes(candles: Sequence[MarketState]) -> float | None:
    if len(candles) < 2:
        return None
    elapsed = candles[-1].timestamp - candles[0].timestamp
    if elapsed < timedelta(0):
        return None
    return elapsed.total_seconds() / 60
