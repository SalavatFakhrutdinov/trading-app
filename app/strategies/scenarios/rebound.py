"""Rebound scenario evaluation."""

from __future__ import annotations

from collections.abc import Sequence

from app.domain.enums import LevelType, ScenarioType, SignalDirection
from app.domain.market import LevelContext, MarketState, ScenarioContext

from . import ScenarioEvaluation
from .impulse import ImpulseAnalysis


def evaluate_rebound(
    *,
    level: LevelContext,
    candles: Sequence[MarketState],
    impulse: ImpulseAnalysis,
    room_to_target_pct: float,
    far_retest_bias: bool,
    abnormal_approach: bool,
) -> ScenarioEvaluation:
    latest = candles[-1]
    rejection_up = level.level_type is LevelType.SUPPORT and latest.close > level.level_price and latest.low <= level.level_price
    rejection_down = level.level_type is LevelType.RESISTANCE and latest.close < level.level_price and latest.high >= level.level_price
    direction = SignalDirection.LONG if rejection_up else SignalDirection.SHORT if rejection_down else None
    valid = bool(
        direction is not None
        and not impulse.is_valid
        and room_to_target_pct > 0.5
        and (far_retest_bias or abnormal_approach)
    )
    context = ScenarioContext(
        scenario=ScenarioType.REVERSAL,
        impulse_confirmed=False,
        accumulation_confirmed=False,
        room_to_target_pct=max(room_to_target_pct, 0.0),
        local_trend_aligned=False,
        global_trend_aligned=False,
    )
    score = min(1.0, 0.35 + (0.2 if far_retest_bias else 0.0) + (0.15 if abnormal_approach else 0.0))
    return ScenarioEvaluation(valid, direction, ScenarioType.REVERSAL, context, score, ["rebound"])
