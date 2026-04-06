from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.domain.enums import Trend
from app.domain.market import MarketState
from app.strategies.smart_money.displacement import detect_displacement
from app.strategies.smart_money.fvg_detector import detect_fair_value_gaps
from app.strategies.smart_money.liquidity import detect_liquidity_sweep
from app.strategies.smart_money.market_structure import analyze_market_structure


def test_smart_money_modules() -> None:
    candles = [
        MarketState(timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc) + timedelta(minutes=i), symbol="ETHUSDT", timeframe="15m", open=100+i, high=103+i, low=99+i, close=102+i, volume=1000)
        for i in range(20)
    ]
    sweep_candles = candles[-2:] + [MarketState(timestamp=datetime(2024, 1, 2, tzinfo=timezone.utc), symbol="ETHUSDT", timeframe="15m", open=120, high=130, low=118, close=121, volume=1000)]
    fvg_candles = [
        MarketState(timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc), symbol="ETHUSDT", timeframe="15m", open=100, high=102, low=99, close=101, volume=1000),
        MarketState(timestamp=datetime(2024, 1, 1, 0, 15, tzinfo=timezone.utc), symbol="ETHUSDT", timeframe="15m", open=102, high=104, low=101, close=103, volume=1000),
        MarketState(timestamp=datetime(2024, 1, 1, 0, 30, tzinfo=timezone.utc), symbol="ETHUSDT", timeframe="15m", open=106, high=108, low=105, close=107, volume=1000),
    ]
    displacement = detect_displacement(candles)
    structure = analyze_market_structure(candles)
    liquidity = detect_liquidity_sweep(sweep_candles)
    fvgs = detect_fair_value_gaps(fvg_candles)
    assert displacement.detected is True
    assert displacement.body_ratio > 0
    assert structure.trend is Trend.BULLISH
    assert liquidity.swept_high is True
    assert liquidity.classification == "buy_side_sweep"
    assert fvgs
    assert fvgs[0].size > 0
    assert fvgs[0].midpoint > fvgs[0].lower_bound
