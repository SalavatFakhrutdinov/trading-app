"""Minimal lifecycle orchestration primitives."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from app.core.errors import LifecycleError


class LifecycleComponent(Protocol):
    name: str

    async def start(self) -> None: ...

    async def stop(self) -> None: ...


@dataclass(slots=True)
class LifecycleManager:
    """Registers components and coordinates startup and shutdown."""

    def __init__(self) -> None:
        self._components: list[LifecycleComponent] = []
        self._started: list[LifecycleComponent] = []

    def register(self, component: LifecycleComponent) -> None:
        if any(existing.name == component.name for existing in self._components):
            raise LifecycleError(f"Component already registered: {component.name}")
        self._components.append(component)

    async def start(self) -> None:
        for component in self._components:
            try:
                await component.start()
            except Exception as exc:
                await self.stop()
                raise LifecycleError(f"Failed to start component: {component.name}") from exc
            self._started.append(component)

    async def stop(self) -> None:
        errors: list[Exception] = []
        while self._started:
            component = self._started.pop()
            try:
                await component.stop()
            except Exception as exc:
                errors.append(exc)
        if errors:
            raise LifecycleError(f"Failed to stop {len(errors)} component(s)")
