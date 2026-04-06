"""Explicit serialization helpers for storage and artifacts.

Serialization stays separate from repository and artifact writing concerns so
backends remain passive and replaceable.
"""

from __future__ import annotations

from dataclasses import asdict, is_dataclass
from datetime import date, datetime
from enum import Enum
from pathlib import Path
from typing import Any

from pydantic import BaseModel


def to_jsonable(value: Any) -> Any:
    """Convert supported domain objects into JSON-safe primitives."""

    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, BaseModel):
        return {key: to_jsonable(item) for key, item in value.model_dump(mode="python").items()}
    if is_dataclass(value):
        return {key: to_jsonable(item) for key, item in asdict(value).items()}
    if isinstance(value, dict):
        return {str(key): to_jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [to_jsonable(item) for item in value]
    raise TypeError(f"Unsupported value for serialization: {type(value)!r}")


def to_jsonable_dict(value: Any) -> dict[str, Any]:
    """Serialize an object expected to produce a top-level mapping."""

    serialized = to_jsonable(value)
    if not isinstance(serialized, dict):
        raise TypeError(f"Expected mapping after serialization, got {type(serialized)!r}")
    return serialized
