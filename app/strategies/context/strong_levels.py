"""Gerchik-style strong D1 level detection."""

from __future__ import annotations

from dataclasses import dataclass
from collections.abc import Sequence
from datetime import datetime

from app.domain.enums import LevelType, RetestType
from app.domain.market import LevelContext, MarketState


@dataclass(slots=True)
class _LevelZone:
    center_price: float
    lower_bound: float
    upper_bound: float
    level_type: LevelType
    reaction_count: int
    rejection_score: float
    bounce_score: float
    last_touch_at: datetime
    is_extremum: bool


def detect_strong_levels(
    d1_history: Sequence[MarketState],
    *,
    tolerance_pct: float = 0.005,
) -> list[LevelContext]:
    if len(d1_history) < 3:
        return []

    candidates: list[tuple[float, LevelType, datetime, bool, float, float]] = []
    highest_high = max(candle.high for candle in d1_history)
    lowest_low = min(candle.low for candle in d1_history)

    for index in range(1, len(d1_history) - 1):
        prev_candle, candle, next_candle = d1_history[index - 1], d1_history[index], d1_history[index + 1]
        if candle.high >= prev_candle.high and candle.high >= next_candle.high:
            rejection_magnitude = max(candle.high - max(prev_candle.close, next_candle.close), 0.0)
            bounce_distance = max(candle.high - min(prev_candle.low, next_candle.low), 0.0)
            candidates.append(
                (
                    candle.high,
                    LevelType.RESISTANCE,
                    candle.timestamp,
                    candle.high >= highest_high,
                    rejection_magnitude,
                    bounce_distance,
                )
            )
        if candle.low <= prev_candle.low and candle.low <= next_candle.low:
            rejection_magnitude = max(min(prev_candle.close, next_candle.close) - candle.low, 0.0)
            bounce_distance = max(max(prev_candle.high, next_candle.high) - candle.low, 0.0)
            candidates.append(
                (
                    candle.low,
                    LevelType.SUPPORT,
                    candle.timestamp,
                    candle.low <= lowest_low,
                    rejection_magnitude,
                    bounce_distance,
                )
            )

    zones: list[_LevelZone] = []
    for price, level_type, timestamp, is_extremum, rejection_magnitude, bounce_distance in candidates:
        zone_half_width = price * tolerance_pct
        matched = next(
            (
                zone for zone in zones
                if zone.level_type is level_type and zone.lower_bound <= price <= zone.upper_bound
            ),
            None,
        )
        if matched is None:
            zones.append(
                _LevelZone(
                    center_price=price,
                    lower_bound=price - zone_half_width,
                    upper_bound=price + zone_half_width,
                    level_type=level_type,
                    reaction_count=1,
                    rejection_score=rejection_magnitude / max(price, 1.0),
                    bounce_score=bounce_distance / max(price, 1.0),
                    last_touch_at=timestamp,
                    is_extremum=is_extremum,
                )
            )
            continue

        total_reactions = matched.reaction_count + 1
        matched.center_price = ((matched.center_price * matched.reaction_count) + price) / total_reactions
        matched.reaction_count = total_reactions
        matched.lower_bound = min(matched.lower_bound, price - zone_half_width)
        matched.upper_bound = max(matched.upper_bound, price + zone_half_width)
        matched.last_touch_at = max(matched.last_touch_at, timestamp)
        matched.is_extremum = matched.is_extremum or is_extremum
        matched.rejection_score += rejection_magnitude / max(price, 1.0)
        matched.bounce_score += bounce_distance / max(price, 1.0)

    levels = [
        LevelContext(
            level_price=zone.center_price,
            timeframe="D1",
            level_type=zone.level_type,
            strength_score=_score_zone(zone),
            zone_width_pct=((zone.upper_bound - zone.lower_bound) / zone.center_price),
            reaction_count=zone.reaction_count,
            last_touch_at=zone.last_touch_at,
            retest_type=RetestType.NONE,
            is_extremum_level=zone.is_extremum,
        )
        for zone in zones
        if zone.reaction_count >= 1
    ]
    return sorted(levels, key=lambda level: (level.strength_score, level.is_extremum_level), reverse=True)


def find_next_level(
    levels: Sequence[LevelContext],
    *,
    reference_price: float,
    direction: str,
) -> LevelContext | None:
    if direction == "up":
        candidates = [level for level in levels if level.level_price > reference_price]
        return min(candidates, key=lambda level: level.level_price, default=None)
    candidates = [level for level in levels if level.level_price < reference_price]
    return max(candidates, key=lambda level: level.level_price, default=None)


def _score_zone(zone: _LevelZone) -> float:
    reaction_component = min(0.4, zone.reaction_count * 0.08)
    rejection_component = min(0.2, zone.rejection_score * 4)
    bounce_component = min(0.15, zone.bounce_score * 2.5)
    extremum_component = 0.2 if zone.is_extremum else 0.0
    noise_penalty = 0.1 if zone.reaction_count == 1 and not zone.is_extremum else 0.0
    return max(0.0, min(1.0, 0.15 + reaction_component + rejection_component + bounce_component + extremum_component - noise_penalty))
