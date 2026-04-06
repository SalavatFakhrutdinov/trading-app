from __future__ import annotations

import pytest

from app.ai.model_client import MockModelClient, ModelClientError


async def test_model_client_mock_works_offline_and_times_out() -> None:
    client = MockModelClient({"action": "BUY", "confidence": 0.9, "reasoning": "ok"})
    response = await client.generate({}, timeout_seconds=1)
    assert response["action"] == "BUY"

    slow_client = MockModelClient({"action": "BUY", "confidence": 0.9, "reasoning": "ok"}, delay_seconds=0.1)
    with pytest.raises(ModelClientError):
        await slow_client.generate({}, timeout_seconds=0.01)
