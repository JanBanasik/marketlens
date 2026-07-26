from __future__ import annotations

from collections.abc import Callable
from threading import Lock
from time import monotonic


class ComputationCache[T]:
    """Small process-local TTL cache for deterministic derived results."""

    def __init__(self, ttl_seconds: float) -> None:
        self.ttl_seconds = ttl_seconds
        self._values: dict[str, tuple[float, T]] = {}
        self._lock = Lock()

    def get_or_compute(self, key: str, factory: Callable[[], T]) -> T:
        now = monotonic()
        with self._lock:
            cached = self._values.get(key)
            if cached is not None and now - cached[0] <= self.ttl_seconds:
                return cached[1]
        result = factory()
        with self._lock:
            self._values[key] = (now, result)
        return result
