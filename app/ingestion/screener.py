"""Bybit symbol screener with TTL caching."""

from __future__ import annotations

import time
from typing import Any
from collections.abc import Callable

import httpx

from app.core.config import AppConfig
from app.core.errors import ExternalServiceError
from app.core.logger import get_logger
from app.core.retry import RetryPolicy, retry_async


class BybitScreener:
    """Fetches and filters Bybit symbols using the shared app config."""

    def __init__(
        self,
        *,
        config: AppConfig,
        http_client: httpx.AsyncClient | None = None,
        time_func: Callable[[], float] | None = None,
    ) -> None:
        self._config = config
        self._http_client = http_client
        self._time = time_func or time.monotonic
        self._logger = get_logger("app.ingestion.screener")
        self._cached_symbols: list[str] | None = None
        self._cache_expires_at = 0.0

    async def get_symbols(self) -> list[str]:
        now = self._time()
        if self._cached_symbols is not None and now < self._cache_expires_at:
            return list(self._cached_symbols)

        symbols = await retry_async(
            self._fetch_symbols,
            policy=RetryPolicy(
                max_attempts=max(self._config.bybit.reconnect_max_attempts or 3, 1),
                initial_delay=self._config.bybit.reconnect_base_delay_seconds,
                max_delay=self._config.bybit.request_timeout_seconds,
                retry_exceptions=(httpx.HTTPError, ExternalServiceError),
            ),
        )
        self._cached_symbols = symbols
        self._cache_expires_at = now + self._config.bybit.screener_cache_ttl_seconds
        return list(symbols)

    async def _fetch_symbols(self) -> list[str]:
        owns_client = self._http_client is None
        client = self._http_client or httpx.AsyncClient(
            base_url=self._config.bybit.rest_url,
            timeout=self._config.bybit.request_timeout_seconds,
        )
        try:
            response = await client.get("/v5/market/tickers", params={"category": "linear"})
            response.raise_for_status()
            payload = response.json()
            items = payload.get("result", {}).get("list", [])
            if not isinstance(items, list):
                raise ExternalServiceError("Bybit screener returned malformed payload")
            return self._filter_symbols(items)
        except (httpx.HTTPError, ValueError) as exc:
            self._logger.warning("failed to fetch screener symbols", exc_info=exc)
            raise ExternalServiceError("Failed to fetch Bybit symbols") from exc
        finally:
            if owns_client:
                await client.aclose()

    def _filter_symbols(self, items: list[dict[str, Any]]) -> list[str]:
        filtered: list[tuple[str, float]] = []
        min_volume = self._config.market.min_24h_volume_usd
        for item in items:
            symbol = item.get("symbol")
            if not isinstance(symbol, str) or not symbol:
                continue
            volume_usd = self._extract_volume_usd(item)
            if volume_usd < min_volume:
                continue
            filtered.append((symbol, volume_usd))

        filtered.sort(key=lambda item: item[1], reverse=True)
        if self._config.market.symbols_mode == "top100":
            filtered = filtered[:100]

        ranked = [symbol for symbol, _ in filtered]
        return self._merge_anchors(ranked)

    def _merge_anchors(self, ranked: list[str]) -> list[str]:
        merged: list[str] = []
        seen: set[str] = set()
        for symbol in [*self._config.market.anchor_symbols, *ranked]:
            if symbol in seen:
                continue
            seen.add(symbol)
            merged.append(symbol)
        return merged

    def _extract_volume_usd(self, item: dict[str, Any]) -> float:
        turnover = item.get("turnover24h")
        if turnover not in (None, ""):
            return float(turnover)

        volume = item.get("volume24h")
        last_price = item.get("lastPrice")
        if volume in (None, "") or last_price in (None, ""):
            return 0.0
        return float(volume) * float(last_price)
