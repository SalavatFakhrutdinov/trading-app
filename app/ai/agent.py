"""Main advisory AI agent orchestration."""

from __future__ import annotations

from typing import Protocol

from app.ai.context_builder import build_ai_context
from app.ai.memory import AIMemory
from app.ai.model_client import BaseModelClient, ModelClientError
from app.ai.parser import parse_ai_output, safe_hold_decision
from app.ai.prompt_builder import build_prompt_payload
from app.ai.ranking import rank_decision
from app.core.config import AppConfig
from app.domain.decision import AIDecision
from app.domain.market import MarketState
from app.domain.risk import Portfolio
from app.domain.signal import Signal
from app.domain.trade import Trade


class BaseAIAgent(Protocol):
    async def decide(
        self,
        signal: Signal,
        market: MarketState,
        portfolio: Portfolio,
    ) -> AIDecision: ...


class AIAgent:
    """Deterministic advisory AI wrapper over a model client abstraction."""

    def __init__(
        self,
        *,
        config: AppConfig,
        model_client: BaseModelClient,
        memory: AIMemory | None = None,
    ) -> None:
        self._config = config
        self._model_client = model_client
        self._memory = memory or AIMemory(size=config.ai.memory_size)

    async def decide(
        self,
        signal: Signal,
        market: MarketState,
        portfolio: Portfolio,
        *,
        recent_trades: list[Trade] | None = None,
    ) -> AIDecision:
        if not self._config.ai.enabled:
            decision = safe_hold_decision("AI disabled in config", reject_reason="ai_disabled")
            self._memory.add_decision(decision)
            return decision

        if signal.direction.value == "flat":
            decision = safe_hold_decision("No actionable strategy signal", reject_reason="flat_signal")
            self._memory.add_decision(decision)
            return decision

        context = build_ai_context(
            signal=signal,
            market=market,
            portfolio=portfolio,
            recent_trades=recent_trades or self._memory.get_recent_trades(),
            recent_decisions=self._memory.get_recent_decisions(),
            strategy_metadata={"ai_role": self._config.ai.role, **signal.metadata},
        )
        payload = build_prompt_payload(context)

        try:
            raw_response = await self._model_client.generate(
                payload,
                timeout_seconds=self._config.ai.timeout_seconds,
            )
        except ModelClientError:
            decision = safe_hold_decision("Model client failed", reject_reason="model_failure")
            self._memory.add_decision(decision)
            return decision

        parsed = parse_ai_output(
            raw_response,
            signal=signal,
            confidence_threshold=self._config.ai.confidence_threshold,
        )
        ranked = rank_decision(
            parsed,
            context=context,
            confidence_threshold=self._config.ai.confidence_threshold,
        )
        self._memory.add_decision(ranked.decision)
        return ranked.decision
