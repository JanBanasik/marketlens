from datetime import UTC, datetime, timedelta

from marketlens.data.cache.memory import MemoryTTLCache


def test_stale_cache_is_never_silently_returned() -> None:
    current = datetime(2026, 1, 1, tzinfo=UTC)

    def clock() -> datetime:
        return current

    cache: MemoryTTLCache[str] = MemoryTTLCache(10, clock=clock)
    cache.set("quote", "value")
    current += timedelta(seconds=11)
    assert cache.get("quote") is None
    explicit = cache.get("quote", allow_stale=True)
    assert explicit is not None and explicit.stale is True and explicit.age_seconds == 11
