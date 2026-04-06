from __future__ import annotations

import httpx

from app.core.config import load_app_config
from app.ingestion.screener import BybitScreener


async def test_screener_filters_by_volume_and_caches_results() -> None:
    calls = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["count"] += 1
        return httpx.Response(
            200,
            json={
                "result": {
                    "list": [
                        {"symbol": "ETHUSDT", "turnover24h": "50000000"},
                        {"symbol": "XRPUSDT", "turnover24h": "10000000"},
                        {"symbol": "SOLUSDT", "turnover24h": "40000000"},
                    ]
                }
            },
        )

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport, base_url="https://api.bybit.com") as client:
        config = load_app_config("configs/config.yaml")
        screener = BybitScreener(config=config, http_client=client)
        first = await screener.get_symbols()
        second = await screener.get_symbols()

    assert first == ["BTCUSDT", "ETHUSDT", "SOLUSDT"]
    assert second == first
    assert calls["count"] == 1
