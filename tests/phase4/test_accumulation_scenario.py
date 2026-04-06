from __future__ import annotations

from app.domain.enums import LevelType, ScenarioType
from app.domain.market import LevelContext
from app.features.accumulation import AccumulationAnalysis
from app.strategies.scenarios.accumulation import evaluate_accumulation_scenario


def test_accumulation_scenario_valid_and_invalid() -> None:
    level = LevelContext(level_price=100, timeframe="D1", level_type=LevelType.SUPPORT, strength_score=0.8)
    valid = evaluate_accumulation_scenario(level=level, accumulation=AccumulationAnalysis(100, 20, 5, 0.006, 0.001, True, True))
    invalid = evaluate_accumulation_scenario(level=level, accumulation=AccumulationAnalysis(100, 20, 1, 0.03, 0.02, False, False))
    assert valid.valid is True
    assert valid.scenario is ScenarioType.ACCUMULATION
    assert valid.context.scenario is ScenarioType.ACCUMULATION
    assert invalid.valid is False
