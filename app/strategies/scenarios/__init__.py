"""Scenario evaluation exports."""

from dataclasses import dataclass, field

from app.domain.enums import ScenarioType, SignalDirection
from app.domain.market import ScenarioContext


@dataclass(frozen=True, slots=True)
class ScenarioEvaluation:
    valid: bool
    direction: SignalDirection | None
    scenario: ScenarioType
    context: ScenarioContext
    score: float
    tags: list[str] = field(default_factory=list)


from .accumulation import evaluate_accumulation_scenario
from .breakout import evaluate_breakout
from .false_breakout import evaluate_false_breakout
from .impulse import ImpulseAnalysis, analyze_impulse
from .rebound import evaluate_rebound

__all__ = [
    "ImpulseAnalysis",
    "ScenarioEvaluation",
    "analyze_impulse",
    "evaluate_accumulation_scenario",
    "evaluate_breakout",
    "evaluate_false_breakout",
    "evaluate_rebound",
]
