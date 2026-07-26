import time
from pathlib import Path

import pytest
from marketlens.data.cache import ParquetHistoryCache
from marketlens.data.providers.mock import MockMarketDataProvider


@pytest.mark.asyncio
async def test_parquet_cache_persists_metadata_and_exposes_staleness(tmp_path: Path) -> None:
    history = await MockMarketDataProvider(observations=100).get_history("AAPL")
    cache = ParquetHistoryCache(tmp_path, ttl_seconds=0)
    cache.set(history)
    time.sleep(0.001)
    assert cache.get("AAPL", "1d") is None
    stale = cache.get("AAPL", "1d", allow_stale=True)
    assert stale is not None
    assert stale.value.status.data_kind.value == "cached"
    assert stale.value.status.stale is True
    assert stale.value.status.latest_observation == history.status.latest_observation
