"""BTC-only regime analysis."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from app.domain.enums import Trend
from app.domain.market import MarketState
from app.features.sma import price_vs_sma, simple_moving_average
from app.features.volatility import analyze_volatility


@dataclass(frozen=True, slots=True)
class BTCRegimeAnalysis:
    bias: Trend
    close: float
    sma_50: float | None
    sma_200: float | None
    above_sma_50: bool
    above_sma_200: bool
    volatility_regime: str | None


def analyze_btc_regime(history: Sequence[MarketState]) -> BTCRegimeAnalysis:
    if not history:
        raise ValueError("BTC history is required")
    closes = [candle.close for candle in history]
    latest = history[-1]
    sma_50 = simple_moving_average(closes, 50)
    sma_200 = simple_moving_average(closes, 200)
    vol = analyze_volatility(history)
    above_50 = sma_50 is not None and latest.close > sma_50
    above_200 = sma_200 is not None and latest.close > sma_200
    rel_50 = price_vs_sma(latest.close, sma_50)
    rel_200 = price_vs_sma(latest.close, sma_200)
    if (
        rel_50 is not None
        and rel_200 is not None
        and abs(rel_50) < 0.01
        and abs(rel_200) < 0.01
    ):
        bias = Trend.SIDEWAYS
    elif above_50 and above_200 and (rel_50 or 0.0) > 0 and (rel_200 or 0.0) > 0:
        bias = Trend.BULLISH
    elif not above_50 and not above_200 and (rel_50 or -0.01) < 0 and (rel_200 or -0.01) < 0:
        bias = Trend.BEARISH
    else:
        bias = Trend.SIDEWAYS
    return BTCRegimeAnalysis(
        bias=bias,
        close=latest.close,
        sma_50=sma_50,
        sma_200=sma_200,
        above_sma_50=above_50,
        above_sma_200=above_200,
        volatility_regime=vol.regime.value if vol.regime is not None else None,
    )
