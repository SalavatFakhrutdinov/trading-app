"""Deterministic advisory ranking and contextual filtering.

This module is intentionally not a risk engine. It may only use existing
contextual evidence already present in AI context such as confidence, trend
alignment, scenario quality, room-to-target, and orderflow evidence.

It must not make capital allocation, leverage, portfolio limit, or sizing
decisions.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from app.ai.context_builder import AIContext
from app.ai.parser import safe_hold_decision
from app.domain.decision import AIDecision
from app.domain.enums import AIAction


@dataclass(frozen=True, slots=True)
class RankingResult:
    decision: AIDecision
    status: str
    reasons: list[str] = field(default_factory=list)
    score_adjustment: float = 0.0


def rank_decision(
    decision: AIDecision,
    *,
    context: AIContext,
    confidence_threshold: float,
) -> RankingResult:
    reasons: list[str] = []
    if decision.action is AIAction.REJECT:
        return RankingResult(decision, "hold", [decision.reject_reason or "rejected"], score_adjustment=0.0)

    if decision.confidence < confidence_threshold:
        return RankingResult(
            safe_hold_decision(
                "Decision downgraded by ranking layer due to low confidence",
                reject_reason="ranking_low_confidence",
                confidence=decision.confidence,
                setup_score=decision.setup_score,
            ),
            "hold",
            ["low_confidence"],
            score_adjustment=-0.3,
        )

    if context.signal.scenario_context is not None:
        if not context.signal.scenario_context.local_trend_aligned:
            reasons.append("local_trend_not_aligned")
        if not context.signal.scenario_context.global_trend_aligned:
            reasons.append("global_trend_not_aligned")
        if context.signal.scenario_context.room_to_target_pct < 1.0:
            reasons.append("limited_room_to_target")

    imbalance = context.orderflow_summary.get("imbalance")
    if isinstance(imbalance, (float, int)) and abs(float(imbalance)) < 0.05:
        reasons.append("weak_orderflow_imbalance")

    if reasons:
        return RankingResult(
            safe_hold_decision(
                "Decision downgraded by contextual ranking checks",
                reject_reason="contextual_filter",
                confidence=decision.confidence,
                setup_score=decision.setup_score,
            ),
            "hold",
            reasons,
            score_adjustment=-0.2,
        )

    return RankingResult(decision, "pass", ["passed"], score_adjustment=0.0)
