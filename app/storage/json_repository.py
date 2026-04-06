"""JSONL-backed passive repository implementation.

This is a file-based backend implementation of the repository contract. It is
not the canonical repository model itself and intentionally keeps serializer
logic separate from persistence mechanics so a future DB backend can implement
the same interface cleanly.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable

from app.storage.serializers import to_jsonable_dict


class JSONRepository:
    """Append-only JSONL repository with simple top-level filtering.

    The repository persists already-formed records and performs no business
    interpretation beyond optional exact-match filtering on stored fields.
    """

    def __init__(
        self,
        path: Path | str,
        *,
        serializer: Callable[[Any], dict[str, Any]] = to_jsonable_dict,
    ) -> None:
        self._path = Path(path)
        self._serializer = serializer
        self._path.parent.mkdir(parents=True, exist_ok=True)

    @property
    def path(self) -> Path:
        return self._path

    def save(self, item: Any) -> None:
        self.save_many([item])

    def save_many(self, items: list[Any]) -> None:
        if not items:
            return
        with self._path.open("a", encoding="utf-8") as handle:
            for item in items:
                handle.write(json.dumps(self._serializer(item), sort_keys=True))
                handle.write("\n")

    def load(self, **filters: Any) -> list[dict[str, Any]]:
        if not self._path.exists():
            return []

        matches: list[dict[str, Any]] = []
        with self._path.open("r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                record = json.loads(line)
                if _matches_filters(record, filters):
                    matches.append(record)
        return matches


def _matches_filters(record: dict[str, Any], filters: dict[str, Any]) -> bool:
    for key, expected in filters.items():
        if record.get(key) != expected:
            return False
    return True
