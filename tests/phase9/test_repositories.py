from __future__ import annotations

import json
from datetime import datetime, timezone

from app.domain.enums import SignalDirection
from app.domain.signal import Signal
from app.storage.base_repository import BaseRepository
from app.storage.json_repository import JSONRepository


def test_json_repository_save_and_load_serialized_records(tmp_path) -> None:
    repository = JSONRepository(tmp_path / "signals.jsonl")
    signal = Signal(
        symbol="ETHUSDT",
        timestamp=datetime(2025, 1, 1, tzinfo=timezone.utc),
        direction=SignalDirection.LONG,
        strength=0.8,
        entry_price=100,
        stop_loss=95,
        take_profit=115,
        metadata={"source": "strategy"},
        setup_tags=["breakout"],
    )

    repository.save(signal)
    lines = (tmp_path / "signals.jsonl").read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1
    raw = json.loads(lines[0])
    assert raw["symbol"] == "ETHUSDT"
    assert raw["timestamp"].endswith("+00:00")

    loaded = repository.load(symbol="ETHUSDT")
    assert len(loaded) == 1
    assert loaded[0]["metadata"]["source"] == "strategy"


def test_json_repository_matches_backend_agnostic_contract_shape(tmp_path) -> None:
    repository: BaseRepository = JSONRepository(tmp_path / "generic.jsonl")
    repository.save({"kind": "signal", "id": 1})
    repository.save_many([{"kind": "signal", "id": 2}, {"kind": "trade", "id": 3}])

    loaded = repository.load(kind="signal")
    assert [item["id"] for item in loaded] == [1, 2]
