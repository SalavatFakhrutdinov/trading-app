from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.domain.enums import LevelType
from app.domain.market import MarketState
from app.strategies.context.strong_levels import detect_strong_levels


def test_strong_levels_detect_support_resistance_and_extremum() -> None:
    history = [
        MarketState(
            timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc) + timedelta(days=index),
            symbol="ETHUSDT",
            timeframe="D1",
            open=100 + index,
            high=high,
            low=low,
            close=100 + index,
            volume=1000.0,
        )
        for index, (high, low) in enumerate([(105, 95), (110, 98), (108, 97), (112, 99), (109, 96), (111, 100)])
    ]
    levels = detect_strong_levels(history)
    assert any(level.level_type is LevelType.RESISTANCE for level in levels)
    assert any(level.level_type is LevelType.SUPPORT for level in levels)
    assert any(level.is_extremum_level for level in levels)
    assert max(level.strength_score for level in levels) > 0.4
    assert any(level.zone_width_pct is not None for level in levels)


def test_strong_levels_reward_repeated_reaction_zones_and_filter_noise() -> None:
    history = [
        MarketState(
            timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc) + timedelta(days=index),
            symbol="ETHUSDT",
            timeframe="D1",
            open=(high + low) / 2,
            high=high,
            low=low,
            close=close,
            volume=1000.0,
        )
        for index, (high, low, close) in enumerate(
            [
                (105.0, 99.0, 104.0),
                (110.0, 101.0, 102.0),
                (106.0, 100.5, 105.0),
                (110.4, 101.2, 102.1),
                (106.3, 100.8, 105.3),
                (110.2, 101.0, 102.3),
                (105.8, 100.7, 104.8),
                (111.5, 102.0, 103.0),
            ]
        )
    ]
    levels = detect_strong_levels(history, tolerance_pct=0.006)
    resistance_levels = [level for level in levels if level.level_type is LevelType.RESISTANCE]
    assert resistance_levels
    strongest = resistance_levels[0]
    assert strongest.reaction_count is not None and strongest.reaction_count >= 3
    assert strongest.zone_width_pct is not None and strongest.zone_width_pct > 0
    assert strongest.strength_score > 0.6
