"""Aggregation layer bridging raw Bybit feeds into canonical market models."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.core.events import EventBus, LiquidationEvent, MarketEvent, OrderBookEvent, TradesEvent
from app.domain.market import MarketState, OrderflowSnapshot


@dataclass(slots=True)
class _MarketAggregateState:
    open: float | None = None
    high: float | None = None
    low: float | None = None
    close: float | None = None
    volume: float = 0.0
    bid: float | None = None
    ask: float | None = None
    orderflow_snapshot: OrderflowSnapshot = field(
        default_factory=lambda: OrderflowSnapshot(bid_depth=0.0, ask_depth=0.0)
    )
    delta: float = 0.0
    cumulative_volume_delta: float = 0.0
    liquidation_buy_volume: float = 0.0
    liquidation_sell_volume: float = 0.0
    recent_trade_count: float = 0.0
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class BybitMarketAggregator:
    """Builds canonical MarketState updates from normalized ingestion events."""

    name = "bybit_market_aggregator"

    def __init__(self, *, event_bus: EventBus, timeframe: str = "tick") -> None:
        self._event_bus = event_bus
        self._timeframe = timeframe
        self._states: dict[str, _MarketAggregateState] = {}

    async def start(self) -> None:
        self._event_bus.subscribe(OrderBookEvent, self._on_orderbook)
        self._event_bus.subscribe(TradesEvent, self._on_trades)
        self._event_bus.subscribe(LiquidationEvent, self._on_liquidations)

    async def stop(self) -> None:
        self._event_bus.unsubscribe(OrderBookEvent, self._on_orderbook)
        self._event_bus.unsubscribe(TradesEvent, self._on_trades)
        self._event_bus.unsubscribe(LiquidationEvent, self._on_liquidations)

    def get_state(self, symbol: str) -> MarketState | None:
        aggregate = self._states.get(symbol)
        if aggregate is None:
            return None
        return self._to_market_state(symbol, aggregate)

    async def _on_orderbook(self, event: OrderBookEvent) -> None:
        state = self._states.setdefault(event.symbol, _MarketAggregateState())
        state.orderflow_snapshot = event.payload
        state.bid = event.payload.best_bid
        state.ask = event.payload.best_ask
        state.updated_at = event.timestamp
        await self._publish_if_ready(event.symbol)

    async def _on_trades(self, event: TradesEvent) -> None:
        state = self._states.setdefault(event.symbol, _MarketAggregateState())
        price = float(event.payload["last_price"])
        state.open = price if state.open is None else state.open
        state.high = price if state.high is None else max(state.high, price)
        state.low = price if state.low is None else min(state.low, price)
        state.close = price
        state.volume += float(event.payload["buy_volume"]) + float(event.payload["sell_volume"])
        state.delta = float(event.payload["delta"])
        state.cumulative_volume_delta = float(event.payload["cumulative_volume_delta"])
        state.recent_trade_count = float(event.payload["trade_count"])
        state.updated_at = event.payload["timestamp"]
        await self._publish_if_ready(event.symbol)

    async def _on_liquidations(self, event: LiquidationEvent) -> None:
        state = self._states.setdefault(event.symbol, _MarketAggregateState())
        state.liquidation_buy_volume = float(event.payload["buy_volume"])
        state.liquidation_sell_volume = float(event.payload["sell_volume"])
        state.updated_at = event.payload["timestamp"]
        await self._publish_if_ready(event.symbol)

    async def _publish_if_ready(self, symbol: str) -> None:
        market_state = self.get_state(symbol)
        if market_state is None:
            return
        await self._event_bus.publish(
            MarketEvent(
                source=self.name,
                payload=market_state,
            )
        )

    def _to_market_state(self, symbol: str, aggregate: _MarketAggregateState) -> MarketState | None:
        reference_price = aggregate.close
        if reference_price is None and aggregate.bid is not None and aggregate.ask is not None:
            reference_price = (aggregate.bid + aggregate.ask) / 2
        elif reference_price is None:
            reference_price = aggregate.bid or aggregate.ask

        if reference_price is None:
            return None

        open_price = aggregate.open if aggregate.open is not None else reference_price
        high = aggregate.high if aggregate.high is not None else reference_price
        low = aggregate.low if aggregate.low is not None else reference_price
        close = aggregate.close if aggregate.close is not None else reference_price

        high = max(high, open_price, close, reference_price)
        low = min(low, open_price, close, reference_price)

        orderflow = {
            "bid_depth": aggregate.orderflow_snapshot.bid_depth,
            "ask_depth": aggregate.orderflow_snapshot.ask_depth,
            "imbalance": aggregate.orderflow_snapshot.imbalance or 0.0,
            "delta": aggregate.delta,
            "cumulative_volume_delta": aggregate.cumulative_volume_delta,
            "liquidation_buy_volume": aggregate.liquidation_buy_volume,
            "liquidation_sell_volume": aggregate.liquidation_sell_volume,
            "recent_trade_count": aggregate.recent_trade_count,
        }
        if aggregate.orderflow_snapshot.best_bid is not None:
            orderflow["best_bid"] = aggregate.orderflow_snapshot.best_bid
        if aggregate.orderflow_snapshot.best_ask is not None:
            orderflow["best_ask"] = aggregate.orderflow_snapshot.best_ask

        return MarketState(
            timestamp=aggregate.updated_at,
            symbol=symbol,
            timeframe=self._timeframe,
            open=open_price,
            high=high,
            low=low,
            close=close,
            volume=aggregate.volume,
            bid=aggregate.bid,
            ask=aggregate.ask,
            indicators={},
            features={},
            volume_profile={},
            orderflow=orderflow,
        )
