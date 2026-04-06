"""Main deterministic strategy orchestrator."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from app.core.config import AppConfig
from app.domain.enums import LevelType, ScenarioType, SignalDirection, Trend
from app.domain.market import LevelContext, MarketState, OrderflowSnapshot
from app.domain.risk import Portfolio
from app.domain.signal import Signal
from app.features.indicators import FeatureEngine
from app.strategies.base_strategy import BaseStrategy
from app.strategies.context.btc_regime import analyze_btc_regime
from app.strategies.context.retest_classifier import classify_retest
from app.strategies.context.strong_levels import detect_strong_levels, find_next_level
from app.strategies.context.trend_detector import detect_trends
from app.strategies.entry.entry_validator import validate_entry
from app.strategies.entry.ltf_confirmation import confirm_ltf
from app.strategies.entry.rr_validator import validate_rr
from app.strategies.scenarios import (
    ScenarioEvaluation,
    analyze_impulse,
    evaluate_accumulation_scenario,
    evaluate_breakout,
    evaluate_false_breakout,
    evaluate_rebound,
)
from app.strategies.smart_money.displacement import detect_displacement
from app.strategies.smart_money.fvg_detector import detect_fair_value_gaps
from app.strategies.smart_money.liquidity import detect_liquidity_sweep
from app.strategies.smart_money.market_structure import analyze_market_structure


@dataclass(frozen=True, slots=True)
class _CollectedHistories:
    d1: list[MarketState]
    h4: list[MarketState]
    h1: list[MarketState]
    m15: list[MarketState]


@dataclass(frozen=True, slots=True)
class _ComputedContext:
    btc_regime: Any
    trends: Any
    levels: list[LevelContext]
    selected_level: LevelContext
    retest: Any
    snapshot: OrderflowSnapshot
    features: Any
    impulse: Any
    room_up: float
    room_down: float


class StrategyRouter(BaseStrategy):
    def __init__(self, config: AppConfig) -> None:
        self._config = config
        self._features = FeatureEngine(config)

    def generate_signal(
        self,
        market: MarketState,
        portfolio: Portfolio | None = None,
        *,
        histories: Mapping[str, Sequence[MarketState]],
        btc_history: Sequence[MarketState] | None = None,
        orderflow_snapshot: OrderflowSnapshot | None = None,
        trades: Sequence[Mapping[str, Any]] = (),
        bid_levels: Sequence[tuple[float, float]] | None = None,
        ask_levels: Sequence[tuple[float, float]] | None = None,
    ) -> Signal:
        collected = self._collect_histories(histories)
        if not all((collected.d1, collected.h4, collected.h1, collected.m15)):
            return self._flat_signal(market, reason="missing_timeframes")

        computed = self._compute_context(
            market=market,
            histories=histories,
            collected=collected,
            btc_history=btc_history,
            orderflow_snapshot=orderflow_snapshot,
            trades=trades,
            bid_levels=bid_levels,
            ask_levels=ask_levels,
        )
        if computed is None:
            return self._flat_signal(market, reason="no_levels")

        scenario = self._evaluate_scenarios(computed, collected)
        if scenario is None:
            return self._flat_signal(market, reason="no_valid_scenario")
        if scenario.direction is None:
            return self._flat_signal(market, reason="no_direction")

        entry, stop, target = self._build_candidate_signal(
            market=market,
            level=computed.retest.level,
            scenario=scenario,
            levels=computed.levels,
        )
        validated = self._validate_candidate(
            market=market,
            histories=histories,
            scenario=scenario,
            level=computed.retest.level,
            collected=collected,
            levels=computed.levels,
            entry=entry,
            stop=stop,
            target=target,
        )
        if validated is None:
            return self._flat_signal(market, reason="candidate_invalid")

        return self._finalize_signal(
            market=market,
            portfolio=portfolio,
            scenario=scenario,
            computed=computed,
            collected=collected,
            entry=entry,
            stop=stop,
            target=target,
            ltf=validated["ltf"],
            rr=validated["rr"],
        )

    def _collect_histories(
        self,
        histories: Mapping[str, Sequence[MarketState]],
    ) -> _CollectedHistories:
        return _CollectedHistories(
            d1=list(histories.get("D1", ())),
            h4=list(histories.get("H4", ())),
            h1=list(histories.get("H1", ())),
            m15=list(histories.get("15m", ())),
        )

    def _compute_context(
        self,
        *,
        market: MarketState,
        histories: Mapping[str, Sequence[MarketState]],
        collected: _CollectedHistories,
        btc_history: Sequence[MarketState] | None,
        orderflow_snapshot: OrderflowSnapshot | None,
        trades: Sequence[Mapping[str, Any]],
        bid_levels: Sequence[tuple[float, float]] | None,
        ask_levels: Sequence[tuple[float, float]] | None,
    ) -> _ComputedContext | None:
        btc_regime = analyze_btc_regime(btc_history or collected.d1)
        trends = detect_trends(histories)
        levels = detect_strong_levels(collected.d1)
        if not levels:
            return None
        selected = self._select_level(levels, market.close)
        retest = classify_retest(
            collected.d1,
            selected,
            near_retest_days=self._config.strategy.near_retest_days,
        )
        snapshot = self._build_snapshot(market, orderflow_snapshot)
        features = self._features.compute(
            market_history=collected.m15,
            orderflow_snapshot=snapshot,
            trades=trades,
            bid_levels=bid_levels,
            ask_levels=ask_levels,
            level_price=retest.level.level_price,
        )
        impulse = analyze_impulse(collected.m15)
        next_up = find_next_level(levels, reference_price=selected.level_price, direction="up")
        next_down = find_next_level(levels, reference_price=selected.level_price, direction="down")
        room_up = (
            ((next_up.level_price - market.close) / market.close * 100)
            if next_up and next_up.level_price > market.close
            else 0.0
        )
        room_down = (
            ((market.close - next_down.level_price) / market.close * 100)
            if next_down and next_down.level_price < market.close
            else 0.0
        )
        return _ComputedContext(
            btc_regime=btc_regime,
            trends=trends,
            levels=levels,
            selected_level=selected,
            retest=retest,
            snapshot=snapshot,
            features=features,
            impulse=impulse,
            room_up=room_up,
            room_down=room_down,
        )

    def _select_level(self, levels: Sequence[LevelContext], reference_price: float) -> LevelContext:
        return min(
            levels,
            key=lambda level: (
                abs(level.level_price - reference_price),
                -(level.reaction_count or 0),
                -level.strength_score,
            ),
        )

    def _build_snapshot(
        self,
        market: MarketState,
        orderflow_snapshot: OrderflowSnapshot | None,
    ) -> OrderflowSnapshot:
        return orderflow_snapshot or OrderflowSnapshot(
            best_bid=market.bid,
            best_ask=market.ask,
            bid_depth=market.orderflow.get("bid_depth", 0.0),
            ask_depth=market.orderflow.get("ask_depth", 0.0),
            imbalance=market.orderflow.get("imbalance"),
            delta=market.orderflow.get("delta"),
            cumulative_volume_delta=market.orderflow.get("cumulative_volume_delta"),
            liquidation_buy_volume=market.orderflow.get("liquidation_buy_volume"),
            liquidation_sell_volume=market.orderflow.get("liquidation_sell_volume"),
        )

    def _evaluate_scenarios(
        self,
        computed: _ComputedContext,
        collected: _CollectedHistories,
    ) -> ScenarioEvaluation | None:
        abnormal_approach = bool(computed.features.indicators["abnormal_bar"])
        breakout = evaluate_breakout(
            level=computed.retest.level,
            candles=collected.m15,
            impulse=computed.impulse,
            room_to_target_pct=(
                computed.room_up
                if computed.selected_level.level_type is LevelType.RESISTANCE
                else computed.room_down
            ),
        )
        rebound = evaluate_rebound(
            level=computed.retest.level,
            candles=collected.m15,
            impulse=computed.impulse,
            room_to_target_pct=(
                computed.room_up
                if computed.selected_level.level_type is LevelType.SUPPORT
                else computed.room_down
            ),
            far_retest_bias=computed.retest.is_far_retest,
            abnormal_approach=abnormal_approach,
        )
        false_breakout = evaluate_false_breakout(
            level=computed.retest.level,
            candles=collected.m15[-8:],
            impulse=computed.impulse,
            window_min=self._config.strategy.false_breakout_window_min,
            window_max=self._config.strategy.false_breakout_window_max,
        )
        accumulation = evaluate_accumulation_scenario(
            level=computed.retest.level,
            accumulation=computed.features.accumulation,
        )
        candidates = [breakout, rebound, false_breakout, accumulation]
        valid_candidates = [candidate for candidate in candidates if candidate.valid]
        if not valid_candidates:
            return None
        return max(valid_candidates, key=lambda item: item.score)

    def _build_candidate_signal(
        self,
        *,
        market: MarketState,
        level: LevelContext,
        scenario: ScenarioEvaluation,
        levels: Sequence[LevelContext],
    ) -> tuple[float, float, float]:
        return self._build_trade_levels(
            market=market,
            level=level,
            scenario=scenario,
            levels=levels,
        )

    def _validate_candidate(
        self,
        *,
        market: MarketState,
        histories: Mapping[str, Sequence[MarketState]],
        scenario: ScenarioEvaluation,
        level: LevelContext,
        collected: _CollectedHistories,
        levels: Sequence[LevelContext],
        entry: float,
        stop: float,
        target: float,
    ) -> dict[str, Any] | None:
        ltf = confirm_ltf(histories, direction=scenario.direction)
        if not ltf.confirmed:
            return None

        structural_target = (
            find_next_level(levels, reference_price=entry, direction="up").level_price
            if scenario.direction is SignalDirection.LONG and find_next_level(levels, reference_price=entry, direction="up") is not None
            else find_next_level(levels, reference_price=entry, direction="down").level_price
            if scenario.direction is SignalDirection.SHORT and find_next_level(levels, reference_price=entry, direction="down") is not None
            else target
        )
        rr = validate_rr(
            direction=scenario.direction,
            entry_price=entry,
            stop_loss=stop,
            take_profit=target,
            min_rr=self._config.strategy.min_rr,
            structural_target_price=structural_target,
        )
        entry_valid = validate_entry(
            direction=scenario.direction,
            scenario=scenario.scenario,
            entry_price=entry,
            stop_loss=stop,
            take_profit=target,
            rr_validation=rr,
        )
        if not rr.is_valid or not entry_valid.valid:
            return None
        return {"ltf": ltf, "rr": rr}

    def _finalize_signal(
        self,
        *,
        market: MarketState,
        portfolio: Portfolio | None,
        scenario: ScenarioEvaluation,
        computed: _ComputedContext,
        collected: _CollectedHistories,
        entry: float,
        stop: float,
        target: float,
        ltf: Any,
        rr: Any,
    ) -> Signal:
        structure = analyze_market_structure(collected.h1)
        displacement = detect_displacement(collected.m15)
        liquidity = detect_liquidity_sweep(collected.m15[-3:])
        fvgs = detect_fair_value_gaps(collected.m15[-5:])
        updated_context = scenario.context.model_copy(
            update={
                "local_trend_aligned": computed.trends.local_trend
                == (Trend.BULLISH if scenario.direction is SignalDirection.LONG else Trend.BEARISH),
                "global_trend_aligned": computed.trends.global_trend
                == (Trend.BULLISH if scenario.direction is SignalDirection.LONG else Trend.BEARISH),
                "room_to_target_pct": rr.room_to_target_pct,
            }
        )
        tags = [
            *scenario.tags,
            *ltf.tags,
            *liquidity.tags,
            f"btc_{computed.btc_regime.bias.value}",
            f"global_{computed.trends.global_trend.value}",
            f"local_{computed.trends.local_trend.value}",
            f"structure_{structure.trend.value}",
        ]
        if displacement.detected:
            tags.append("displacement")
        if liquidity.classification is not None:
            tags.append(liquidity.classification)
        if structure.structure_break is not None:
            tags.append(structure.structure_break)
        if fvgs:
            tags.append("fvg_present")

        return Signal(
            symbol=market.symbol,
            timestamp=market.timestamp,
            direction=scenario.direction,
            strength=min(1.0, scenario.score),
            entry_price=entry,
            stop_loss=stop,
            take_profit=target,
            metadata={
                "btc_regime": computed.btc_regime.bias.value,
                "rr": rr.raw_rr,
                "structural_rr_valid": rr.structural_rr_valid,
                "rr_rejection_reason": rr.rejection_reason,
                "portfolio_present": portfolio is not None,
            },
            level_context=computed.retest.level,
            scenario_context=updated_context,
            setup_tags=tags,
        )

    def _build_trade_levels(
        self,
        *,
        market: MarketState,
        level: LevelContext,
        scenario: ScenarioEvaluation,
        levels: Sequence[LevelContext],
    ) -> tuple[float, float, float]:
        atr_proxy = max((market.high - market.low), market.close * 0.005)
        entry = market.close
        if scenario.direction is SignalDirection.LONG:
            stop = min(level.level_price, market.low) - atr_proxy * 0.25
            next_level = find_next_level(levels, reference_price=entry, direction="up")
            target = next_level.level_price if next_level is not None else entry + (entry - stop) * self._config.strategy.min_rr
        else:
            stop = max(level.level_price, market.high) + atr_proxy * 0.25
            next_level = find_next_level(levels, reference_price=entry, direction="down")
            target = next_level.level_price if next_level is not None else entry - (stop - entry) * self._config.strategy.min_rr
        return entry, stop, target

    def _flat_signal(self, market: MarketState, *, reason: str) -> Signal:
        return Signal(
            symbol=market.symbol,
            timestamp=market.timestamp,
            direction=SignalDirection.FLAT,
            strength=0.0,
            entry_price=market.close,
            stop_loss=market.close,
            take_profit=market.close,
            metadata={"reason": reason},
            level_context=None,
            scenario_context=None,
            setup_tags=[],
        )
