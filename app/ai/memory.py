"""Short-term in-memory AI advisory memory."""

from __future__ import annotations

from collections import deque
from typing import Deque

from app.domain.decision import AIDecision
from app.domain.trade import Trade


class AIMemory:
    """Bounded in-memory storage for recent AI context."""

    def __init__(self, size: int = 50) -> None:
        self._recent_trades: Deque[Trade] = deque(maxlen=size)
        self._recent_decisions: Deque[AIDecision] = deque(maxlen=size)

    def add_trade(self, trade: Trade) -> None:
        self._recent_trades.append(trade)

    def add_decision(self, decision: AIDecision) -> None:
        self._recent_decisions.append(decision)

    def get_recent_trades(self) -> list[Trade]:
        return list(self._recent_trades)

    def get_recent_decisions(self) -> list[AIDecision]:
        return list(self._recent_decisions)
