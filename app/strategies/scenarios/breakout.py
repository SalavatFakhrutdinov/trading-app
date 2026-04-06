"""Breakout scenario evaluation."""

from __future__ import annotations

from collections.abc import Sequence

from app.domain.enums import LevelType, ScenarioType, SignalDirection
from app.domain.market import LevelContext, MarketState, ScenarioContext

from . import ScenarioEvaluation
from .impulse import ImpulseAnalysis


def evaluate_breakout(
    *,
    level: LevelContext,
    candles: Sequence[MarketState],
    impulse: ImpulseAnalysis,
    room_to_target_pct: float,
) -> ScenarioEvaluation:
    latest = candles[-1]
    crossed_up = latest.close > level.level_price and level.level_type is LevelType.RESISTANCE
    crossed_down = latest.close < level.level_price and level.level_type is LevelType.SUPPORT
    direction = SignalDirection.LONG if crossed_up else SignalDirection.SHORT if crossed_down else None
    close_near_extreme = False
    if direction is SignalDirection.LONG:
        close_near_extreme = latest.close >= latest.high - (latest.high - latest.low) * 0.2
    elif direction is SignalDirection.SHORT:
        close_near_extreme = latest.close <= latest.low + (latest.high - latest.low) * 0.2

    smooth_approach = True
    if len(candles) >= 3:
        approach_ranges = [candle.high - candle.low for candle in candles[-3:-1]]
        smooth_approach = max(approach_ranges) <= (latest.high - latest.low)

    valid = bool(
        direction is not None
        and impulse.is_valid
        and impulse.direction is direction
        and close_near_extreme
        and smooth_approach
        and room_to_target_pct > 0.5
    )
    context = ScenarioContext(
        scenario=ScenarioType.BREAKOUT,
        impulse_confirmed=impulse.is_valid,
        accumulation_confirmed=False,
        room_to_target_pct=max(room_to_target_pct, 0.0),
        local_trend_aligned=False,
        global_trend_aligned=False,
    )
    score = min(1.0, 0.4 + room_to_target_pct / 10 + (0.2 if close_near_extreme else 0.0))
    return ScenarioEvaluation(valid, direction, ScenarioType.BREAKOUT, context, score, ["breakout"])
