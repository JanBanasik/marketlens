from __future__ import annotations

import hashlib
from datetime import UTC, datetime, timedelta

import numpy as np

from marketlens.common.errors import InstrumentNotFoundError, InvalidIntervalError
from marketlens.data.models import (
    AssetType,
    CompanyProfile,
    DataKind,
    HistorySeries,
    Instrument,
    InstrumentSearchResult,
    MarketDataStatus,
    MarketMover,
    MarketOverview,
    MarketSection,
    NewsArticle,
    OHLCVBar,
    Quote,
)


class MockMarketDataProvider:
    """Deterministic synthetic provider containing intentional quantitative events."""

    name = "MarketLens Synthetic"
    _anchor = datetime(2026, 7, 24, 20, 0, tzinfo=UTC)
    _instruments = (
        Instrument(
            symbol="AAPL",
            name="Apple Inc.",
            exchange="NASDAQ",
            asset_type=AssetType.EQUITY,
            currency="USD",
        ),
        Instrument(
            symbol="MSFT",
            name="Microsoft Corporation",
            exchange="NASDAQ",
            asset_type=AssetType.EQUITY,
            currency="USD",
        ),
        Instrument(
            symbol="NVDA",
            name="NVIDIA Corporation",
            exchange="NASDAQ",
            asset_type=AssetType.EQUITY,
            currency="USD",
        ),
        Instrument(
            symbol="SPY",
            name="SPDR S&P 500 ETF Trust",
            exchange="NYSE Arca",
            asset_type=AssetType.ETF,
            currency="USD",
        ),
        Instrument(
            symbol="QQQ",
            name="Invesco QQQ Trust",
            exchange="NASDAQ",
            asset_type=AssetType.ETF,
            currency="USD",
        ),
        Instrument(
            symbol="DIA",
            name="SPDR Dow Jones Industrial Average ETF",
            exchange="NYSE Arca",
            asset_type=AssetType.ETF,
            currency="USD",
        ),
        Instrument(
            symbol="IWM",
            name="iShares Russell 2000 ETF",
            exchange="NYSE Arca",
            asset_type=AssetType.ETF,
            currency="USD",
        ),
        Instrument(
            symbol="EURUSD",
            name="Euro / US Dollar",
            exchange="FX",
            asset_type=AssetType.FX,
            currency="USD",
        ),
        Instrument(
            symbol="GLD",
            name="SPDR Gold Shares",
            exchange="NYSE Arca",
            asset_type=AssetType.COMMODITY,
            currency="USD",
        ),
        Instrument(
            symbol="TLT",
            name="iShares 20+ Year Treasury Bond ETF",
            exchange="NASDAQ",
            asset_type=AssetType.YIELD,
            currency="USD",
        ),
    )

    def __init__(self, observations: int = 1500) -> None:
        self.observations = observations
        self._bars: dict[str, list[OHLCVBar]] = {}

    def _instrument(self, symbol: str) -> Instrument:
        normalized = symbol.upper()
        for instrument in self._instruments:
            if instrument.symbol == normalized:
                return instrument
        raise InstrumentNotFoundError(f"Instrument {normalized} was not found")

    def _seed(self, symbol: str) -> int:
        return int.from_bytes(hashlib.sha256(symbol.encode()).digest()[:4], "big")

    def _status(self, latest: datetime) -> MarketDataStatus:
        return MarketDataStatus(
            source_id="marketlens_mock",
            source_url="https://github.com/JanBanasik/marketlens",
            provider=self.name,
            latest_observation=latest,
            data_kind=DataKind.SIMULATED,
            exchange_timezone="America/New_York",
            synthetic=True,
        )

    def _generate(self, symbol: str) -> list[OHLCVBar]:
        if symbol in self._bars:
            return self._bars[symbol]
        self._instrument(symbol)
        rng = np.random.default_rng(self._seed(symbol))
        benchmark_rng = np.random.default_rng(90210)
        n = self.observations
        benchmark_returns = benchmark_rng.normal(0.00035, 0.009, n)
        idiosyncratic = rng.normal(0.0002, 0.007, n)
        beta = 0.75 + (self._seed(symbol) % 55) / 100
        returns = beta * benchmark_returns + idiosyncratic

        # Demonstration scenarios: regime expansion, drawdown, gap, return and volume anomaly,
        # followed by a correlation breakdown near the latest observation.
        returns[-90:-70] -= 0.012
        returns[-40:] = rng.normal(0.0001, 0.023, 40)
        returns[-15:] = rng.normal(-0.001, 0.018, 15)
        returns[-1] = -0.061 if symbol not in {"SPY", "DIA"} else -0.019
        start_price = 70 + self._seed(symbol) % 180
        close = start_price * np.exp(np.cumsum(returns))
        previous = np.r_[close[0] / np.exp(returns[0]), close[:-1]]
        overnight = rng.normal(0, 0.0035, n)
        overnight[-8] = 0.048
        open_price = previous * (1 + overnight)
        intraday_spread = np.abs(rng.normal(0.007, 0.003, n))
        high = np.maximum(open_price, close) * (1 + intraday_spread / 2)
        low = np.minimum(open_price, close) * (1 - intraday_spread / 2)
        volume = rng.lognormal(16.0, 0.30, n).astype(np.int64)
        volume[-1] = int(np.mean(volume[-61:-1]) + 4.2 * np.std(volume[-61:-1]))
        dates: list[datetime] = []
        cursor = self._anchor.date()
        while len(dates) < n:
            if cursor.weekday() < 5:
                dates.append(datetime(cursor.year, cursor.month, cursor.day, 20, tzinfo=UTC))
            cursor -= timedelta(days=1)
        dates.reverse()
        bars = [
            OHLCVBar(
                timestamp=dates[i],
                open=float(open_price[i]),
                high=float(high[i]),
                low=float(low[i]),
                close=float(close[i]),
                adjusted_close=float(close[i]),
                volume=int(volume[i]),
            )
            for i in range(n)
        ]
        self._bars[symbol] = bars
        return bars

    async def search_instruments(self, query: str) -> list[InstrumentSearchResult]:
        query = query.strip().upper()
        if not query:
            return []
        results = []
        for item in self._instruments:
            name_match = query in item.name.upper()
            symbol_match = query in item.symbol
            if name_match or symbol_match:
                score = (
                    1.0 if item.symbol == query else (0.9 if item.symbol.startswith(query) else 0.7)
                )
                results.append(InstrumentSearchResult(**item.model_dump(), match_score=score))
        return sorted(results, key=lambda item: (-item.match_score, item.symbol))[:10]

    async def get_instrument(self, symbol: str) -> Instrument:
        return self._instrument(symbol)

    async def get_quote(self, symbol: str) -> Quote:
        instrument = self._instrument(symbol)
        bars = self._generate(instrument.symbol)
        current, previous = bars[-1], bars[-2]
        change = current.close - previous.close
        return Quote(
            symbol=instrument.symbol,
            current_price=current.close,
            absolute_change=change,
            percentage_change=change / previous.close * 100,
            open=current.open,
            high=current.high,
            low=current.low,
            previous_close=previous.close,
            volume=current.volume,
            timestamp=current.timestamp,
            currency=instrument.currency,
            exchange=instrument.exchange,
            status=self._status(current.timestamp),
        )

    async def get_history(
        self,
        symbol: str,
        interval: str = "1d",
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> HistorySeries:
        if interval != "1d":
            raise InvalidIntervalError("Synthetic provider supports daily bars only")
        instrument = self._instrument(symbol)
        bars = self._generate(instrument.symbol)
        selected = [
            b
            for b in bars
            if (start is None or b.timestamp >= start) and (end is None or b.timestamp <= end)
        ]
        if not selected:
            raise InstrumentNotFoundError(
                f"No history available for {instrument.symbol} in this range"
            )
        return HistorySeries(
            symbol=instrument.symbol,
            interval=interval,
            bars=selected,
            status=self._status(selected[-1].timestamp),
        )

    async def get_company_profile(self, symbol: str) -> CompanyProfile:
        instrument = self._instrument(symbol)
        latest = self._generate(instrument.symbol)[-1].timestamp
        return CompanyProfile(
            symbol=instrument.symbol,
            name=instrument.name,
            description="Synthetic instrument profile for the offline MarketLens demonstration.",
            sector="Synthetic data",
            industry="Demonstration",
            status=self._status(latest),
        )

    async def get_benchmark(self, symbol: str = "SPY") -> HistorySeries:
        return await self.get_history(symbol)

    async def get_news(self, symbol: str | None = None, limit: int = 20) -> list[NewsArticle]:
        # Fake financial headlines would be misleading; the API returns an explicit empty state.
        return []

    async def get_market_overview(self) -> MarketOverview:
        async def quotes(symbols: list[str]) -> list[Quote]:
            return [await self.get_quote(symbol) for symbol in symbols]

        indices = await quotes(["SPY", "QQQ", "DIA", "IWM"])
        fx = await quotes(["EURUSD"])
        commodities = await quotes(["GLD"])
        yields = await quotes(["TLT"])
        ranked = sorted(
            [await self.get_quote(item.symbol) for item in self._instruments[:7]],
            key=lambda q: q.percentage_change,
        )
        movers = [
            MarketMover(
                symbol=q.symbol,
                name=self._instrument(q.symbol).name,
                price=q.current_price,
                percentage_change=q.percentage_change,
            )
            for q in ranked
        ]
        status = self._status(indices[0].timestamp)
        return MarketOverview(
            indices=MarketSection(name="Index ETF proxies", supported=True, quotes=indices),
            fx=MarketSection(name="Foreign exchange", supported=True, quotes=fx),
            commodities=MarketSection(
                name="Commodity ETF proxies",
                supported=True,
                reason="GLD is an ETF proxy, not spot gold.",
                quotes=commodities,
            ),
            yields=MarketSection(
                name="Government yield proxies",
                supported=True,
                reason="TLT is a duration-sensitive bond ETF, not a direct yield observation.",
                quotes=yields,
            ),
            breadth=MarketSection(
                name="Market breadth",
                supported=False,
                reason="Synthetic provider does not supply constituent-level breadth.",
            ),
            gainers=list(reversed(movers[-3:])),
            losers=movers[:3],
            risk_regime="high volatility",
            risk_score=82.0,
            news=[],
            status=status,
        )
