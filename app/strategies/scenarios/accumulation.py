"""Accumulation scenario evaluation using phase 3 features."""

from __future__ import annotations

from app.domain.enums import LevelType, ScenarioType, SignalDirection
from app.domain.market import LevelContext, ScenarioContext
from app.features.accumulation import AccumulationAnalysis

from . import ScenarioEvaluation


def evaluate_accumulation_scenario(
    *,
    level: LevelContext,
    accumulation: AccumulationAnalysis | None,
) -> ScenarioEvaluation:
    direction = SignalDirection.LONG if level.level_type is LevelType.SUPPORT else SignalDirection.SHORT
    valid = accumulation is not None and accumulation.is_compressed_near_level
    context = ScenarioContext(
        scenario=ScenarioType.ACCUMULATION,
        impulse_confirmed=False,
        accumulation_confirmed=bool(valid),
        room_to_target_pct=accumulation.range_width_pct * 100 if accumulation is not None else 0.0,
        local_trend_aligned=False,
        global_trend_aligned=False,
    )
    score = min(1.0, 0.3 + accumulation.touches_count * 0.05) if accumulation is not None else 0.0
    return ScenarioEvaluation(valid, direction, ScenarioType.ACCUMULATION, context, score, ["accumulation"])
