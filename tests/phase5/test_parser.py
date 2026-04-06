from __future__ import annotations

from datetime import datetime, timezone

from app.ai.parser import parse_ai_output
from app.domain.enums import AIAction, SignalDirection
from app.domain.signal import Signal


def _signal(direction: SignalDirection = SignalDirection.LONG) -> Signal:
    return Signal(
        symbol="ETHUSDT",
        timestamp=datetime.now(timezone.utc),
        direction=direction,
        strength=0.8,
        entry_price=100,
        stop_loss=95,
        take_profit=115,
        metadata={},
        setup_tags=[],
    )


def test_parser_parses_valid_advisory_output_to_canonical_decision() -> None:
    decision = parse_ai_output(
        {"action": "APPROVE", "confidence": 0.9, "reasoning": "Aligned", "setup_score": 0.8},
        signal=_signal(),
        confidence_threshold=0.6,
    )
    assert decision.action is AIAction.APPROVE


def test_parser_supports_legacy_aliases_and_falls_back_safely() -> None:
    legacy_buy = parse_ai_output(
        {"action": "BUY", "confidence": 0.9, "reasoning": "legacy"},
        signal=_signal(),
        confidence_threshold=0.6,
    )
    legacy_hold = parse_ai_output(
        {"action": "HOLD", "confidence": 0.9, "reasoning": "legacy hold", "reject_reason": "legacy_hold"},
        signal=_signal(),
        confidence_threshold=0.6,
    )
    malformed = parse_ai_output("not-json", signal=_signal(), confidence_threshold=0.6)
    low_conf = parse_ai_output(
        {"action": "APPROVE", "confidence": 0.4, "reasoning": "weak"},
        signal=_signal(),
        confidence_threshold=0.6,
    )
    assert legacy_buy.action is AIAction.APPROVE
    assert legacy_hold.action is AIAction.REJECT
    assert malformed.action is AIAction.REJECT
    assert malformed.reject_reason == "parse_failure"
    assert low_conf.reject_reason == "low_confidence"
