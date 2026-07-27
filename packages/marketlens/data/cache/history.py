from __future__ import annotations

import re
from datetime import UTC, datetime
from pathlib import Path

import polars as pl

from marketlens.data.cache.memory import CacheHit
from marketlens.data.models import (
    DataKind,
    HistorySeries,
    MarketDataStatus,
    OHLCVBar,
    SourceAvailability,
)

_SAFE_KEY = re.compile(r"^[A-Za-z0-9.^=_-]{1,40}$")
_LEGACY_SOURCES: dict[str, tuple[str, str]] = {
    "Alpha Vantage": ("alpha_vantage", "https://www.alphavantage.co/"),
    "Alpaca IEX": ("alpaca", "https://alpaca.markets/data"),
    "MarketLens Synthetic": (
        "marketlens_mock",
        "https://github.com/JanBanasik/marketlens",
    ),
    "Tiingo": ("tiingo", "https://www.tiingo.com/"),
}


class ParquetHistoryCache:
    def __init__(self, directory: Path, ttl_seconds: float) -> None:
        self.directory = directory
        self.ttl_seconds = ttl_seconds
        self.directory.mkdir(parents=True, exist_ok=True)

    def _path(self, symbol: str, interval: str) -> Path:
        key = f"{symbol.upper()}_{interval}"
        if not _SAFE_KEY.fullmatch(key):
            raise ValueError("Unsafe history cache key")
        return self.directory / f"{key}.parquet"

    def set(self, series: HistorySeries) -> None:
        created_at = datetime.now(UTC)
        frame = pl.DataFrame(
            {
                "timestamp": [bar.timestamp for bar in series.bars],
                "open": [bar.open for bar in series.bars],
                "high": [bar.high for bar in series.bars],
                "low": [bar.low for bar in series.bars],
                "close": [bar.close for bar in series.bars],
                "adjusted_close": [bar.adjusted_close for bar in series.bars],
                "volume": [bar.volume for bar in series.bars],
                "provider": [series.status.provider] * len(series.bars),
                "source_id": [series.status.source_id] * len(series.bars),
                "source_url": [str(series.status.source_url)] * len(series.bars),
                "availability": [series.status.availability.value] * len(series.bars),
                "original_kind": [series.status.data_kind.value] * len(series.bars),
                "latest_observation": [series.status.latest_observation] * len(series.bars),
                "exchange_timezone": [series.status.exchange_timezone] * len(series.bars),
                "synthetic": [series.status.synthetic] * len(series.bars),
                "cache_created_at": [created_at] * len(series.bars),
            }
        )
        frame.write_parquet(self._path(series.symbol, series.interval), compression="zstd")

    def get(
        self, symbol: str, interval: str, *, allow_stale: bool = False
    ) -> CacheHit[HistorySeries] | None:
        path = self._path(symbol, interval)
        if not path.exists():
            return None
        frame = pl.read_parquet(path)
        if frame.is_empty():
            return None
        created_at: datetime = frame["cache_created_at"][0]
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=UTC)
        age = max(0.0, (datetime.now(UTC) - created_at).total_seconds())
        stale = age > self.ttl_seconds
        if stale and not allow_stale:
            return None
        bars = [
            OHLCVBar(
                timestamp=row["timestamp"],
                open=row["open"],
                high=row["high"],
                low=row["low"],
                close=row["close"],
                adjusted_close=row["adjusted_close"],
                volume=row["volume"],
            )
            for row in frame.iter_rows(named=True)
        ]
        latest: datetime = frame["latest_observation"][0]
        if latest.tzinfo is None:
            latest = latest.replace(tzinfo=UTC)
        provider = str(frame["provider"][0])
        legacy_source_id, legacy_source_url = _LEGACY_SOURCES.get(
            provider,
            ("legacy_unknown", "https://github.com/JanBanasik/marketlens"),
        )
        source_id = str(frame["source_id"][0]) if "source_id" in frame.columns else legacy_source_id
        source_url = (
            str(frame["source_url"][0]) if "source_url" in frame.columns else legacy_source_url
        )
        availability = (
            SourceAvailability(str(frame["availability"][0]))
            if "availability" in frame.columns
            else SourceAvailability.AVAILABLE
        )
        series = HistorySeries(
            symbol=symbol.upper(),
            interval=interval,
            bars=bars,
            status=MarketDataStatus(
                source_id=source_id,
                source_url=source_url,
                provider=provider,
                latest_observation=latest,
                data_kind=DataKind.CACHED,
                original_data_kind=DataKind(str(frame["original_kind"][0])),
                availability=availability,
                exchange_timezone=frame["exchange_timezone"][0],
                cache_created_at=created_at,
                cache_age_seconds=age,
                stale=stale,
                synthetic=frame["synthetic"][0],
            ),
        )
        return CacheHit(value=series, created_at=created_at, age_seconds=age, stale=stale)
