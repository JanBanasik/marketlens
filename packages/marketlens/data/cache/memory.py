from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from threading import Lock


@dataclass(frozen=True)
class CacheEntry[T]:
    value: T
    created_at: datetime


@dataclass(frozen=True)
class CacheHit[T]:
    value: T
    created_at: datetime
    age_seconds: float
    stale: bool


class MemoryTTLCache[T]:
    def __init__(self, ttl_seconds: float, clock: Callable[[], datetime] | None = None) -> None:
        self.ttl_seconds = ttl_seconds
        self._clock = clock or (lambda: datetime.now(UTC))
        self._entries: dict[str, CacheEntry[T]] = {}
        self._lock = Lock()

    def get(self, key: str, *, allow_stale: bool = False) -> CacheHit[T] | None:
        with self._lock:
            entry = self._entries.get(key)
        if entry is None:
            return None
        age = max(0.0, (self._clock() - entry.created_at).total_seconds())
        stale = age > self.ttl_seconds
        if stale and not allow_stale:
            return None
        return CacheHit(
            value=entry.value, created_at=entry.created_at, age_seconds=age, stale=stale
        )

    def set(self, key: str, value: T) -> CacheEntry[T]:
        entry = CacheEntry(value=value, created_at=self._clock())
        with self._lock:
            self._entries[key] = entry
        return entry

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()
