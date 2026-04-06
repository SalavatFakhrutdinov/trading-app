"""Strategy protocol definitions."""

from __future__ import annotations

from typing import Protocol

from app.domain.market import MarketState
from app.domain.risk import Portfolio
from app.domain.signal import Signal


class BaseStrategy(Protocol):
    def generate_signal(
        self,
        market: MarketState,
        portfolio: Portfolio | None = None,
    ) -> Signal: ...
