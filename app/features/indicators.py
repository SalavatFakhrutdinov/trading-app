"""Facade for reusable feature computation."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from app.core.config import AppConfig
from app.domain.market import MarketState, OrderflowSnapshot
from app.features.accumulation import AccumulationAnalysis, analyze_accumulation
from app.features.atr import build_atr_thresholds, average_true_range, is_abnormal_bar
from app.features.orderflow.delta_estimator import estimate_delta
from app.features.orderflow.liquidity_clusters import LiquidityClusterSummary, detect_liquidity_clusters
from app.features.orderflow.orderbook_imbalance import OrderBookImbalance, calculate_orderbook_imbalance
from app.features.orderflow.tape_reader import TapeMetrics, analyze_tape
from app.features.sma import price_vs_sma, simple_moving_average, sma_relationship
from app.features.volatility import VolatilityAnalysis, analyze_volatility


@dataclass(frozen=True, slots=True)
class FeatureSnapshot:
    indicators: dict[str, float | str | bool | None]
    market_context: dict[str, float | str | bool | None]
    orderflow: dict[str, float | str | bool | None]
    accumulation: AccumulationAnalysis | None
    volatility: VolatilityAnalysis
    tape: TapeMetrics
    imbalance: OrderBookImbalance
    liquidity_clusters: LiquidityClusterSummary | None


class FeatureEngine:
    """Computes deterministic derived features from canonical market inputs."""

    def __init__(self, config: AppConfig) -> None:
        self._config = config

    def compute(
        self,
        *,
        market_history: Sequence[MarketState],
        orderflow_snapshot: OrderflowSnapshot,
        trades: Sequence[Mapping[str, Any]] = (),
        bid_levels: Sequence[tuple[float, float]] | None = None,
        ask_levels: Sequence[tuple[float, float]] | None = None,
        level_price: float | None = None,
    ) -> FeatureSnapshot:
        closes = [candle.close for candle in market_history]
        latest = market_history[-1]
        fast_period = self._config.features.indicators.sma_fast_period
        slow_period = self._config.features.indicators.sma_slow_period
        fast_sma = simple_moving_average(closes, fast_period)
        slow_sma = simple_moving_average(closes, slow_period)
        atr_value = average_true_range(
            market_history,
            period=self._config.features.indicators.atr_period,
        )
        thresholds = build_atr_thresholds(atr_value)
        volatility = analyze_volatility(
            market_history,
            atr_period=self._config.features.indicators.atr_period,
            lookback=self._config.features.volatility.lookback,
            contraction_ratio=self._config.features.volatility.contraction_ratio,
            expansion_ratio=self._config.features.volatility.expansion_ratio,
        )
        accumulation = None
        if level_price is not None:
            accumulation = analyze_accumulation(
                market_history,
                level_price=level_price,
                lookback=self._config.features.accumulation.lookback,
                tolerance_pct=self._config.features.accumulation.level_tolerance_pct,
                narrow_range_threshold_pct=self._config.features.accumulation.narrow_range_threshold_pct,
                min_touches=self._config.features.accumulation.min_touches,
            )

        delta = estimate_delta(
            trades,
            starting_cumulative_delta=orderflow_snapshot.cumulative_volume_delta or 0.0,
        )
        tape = analyze_tape(
            trades,
            large_trade_threshold_notional=self._config.features.orderflow.large_trade_threshold_notional,
            burst_trade_count=self._config.features.orderflow.burst_trade_count,
            burst_volume_threshold=self._config.features.orderflow.burst_volume_threshold,
        )
        imbalance = calculate_orderbook_imbalance(
            orderflow_snapshot,
            top_n=self._config.features.orderflow.imbalance_depth,
            bid_levels=bid_levels,
            ask_levels=ask_levels,
        )
        clusters = None
        if bid_levels is not None and ask_levels is not None:
            clusters = detect_liquidity_clusters(
                current_price=latest.close,
                bid_levels=bid_levels,
                ask_levels=ask_levels,
                min_size=self._config.features.orderflow.liquidity_cluster_threshold,
            )

        indicators = {
            "sma_fast": fast_sma,
            "sma_slow": slow_sma,
            "price_vs_sma_fast": price_vs_sma(latest.close, fast_sma),
            "price_vs_sma_slow": price_vs_sma(latest.close, slow_sma),
            "sma_relationship": sma_relationship(fast_sma, slow_sma),
            "atr": atr_value,
            "abnormal_bar": is_abnormal_bar(
                latest,
                atr_value,
                threshold_multiple=self._config.features.indicators.abnormal_bar_threshold,
            ),
            "atr_threshold_2x": thresholds.x2 if thresholds is not None else None,
            "atr_threshold_2_5x": thresholds.x2_5 if thresholds is not None else None,
            "atr_threshold_3x": thresholds.x3 if thresholds is not None else None,
        }
        market_context = {
            "normalized_atr": volatility.normalized_atr,
            "realized_range_pct": volatility.realized_range_pct,
            "volatility_regime": volatility.regime.value if volatility.regime is not None else None,
            "is_contraction": volatility.is_contraction,
            "is_expansion": volatility.is_expansion,
            "accumulation_touches": accumulation.touches_count if accumulation is not None else None,
            "is_compressed_near_level": (
                accumulation.is_compressed_near_level if accumulation is not None else None
            ),
        }
        orderflow = {
            "buy_volume": delta.buy_volume,
            "sell_volume": delta.sell_volume,
            "net_delta": delta.net_delta,
            "cumulative_volume_delta": delta.cumulative_volume_delta,
            "imbalance_ratio": imbalance.imbalance_ratio,
            "large_trade_count": tape.large_trade_count,
            "largest_trade_notional": tape.largest_trade_notional,
            "burst_detected": tape.burst_detected,
            "liquidation_buy_volume": orderflow_snapshot.liquidation_buy_volume,
            "liquidation_sell_volume": orderflow_snapshot.liquidation_sell_volume,
        }
        return FeatureSnapshot(
            indicators=indicators,
            market_context=market_context,
            orderflow=orderflow,
            accumulation=accumulation,
            volatility=volatility,
            tape=tape,
            imbalance=imbalance,
            liquidity_clusters=clusters,
        )
