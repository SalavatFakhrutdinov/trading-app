"""Passive storage repository contracts.

The contract is intentionally backend-agnostic: file-based JSON, SQLite, or a
future external database backend should all be able to implement it without
bringing business logic into the repository layer.
"""

from __future__ import annotations

from typing import Any, Protocol


class BaseRepository(Protocol):
    """Minimal passive repository contract for persistence backends.

    Repositories store/load already-formed records. They do not interpret
    trading semantics or make business decisions.
    """

    def save(self, item: Any) -> None: ...

    def save_many(self, items: list[Any]) -> None: ...

    def load(self, **filters: Any) -> list[Any]: ...
