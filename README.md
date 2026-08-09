# MarketLens

[![License: MIT](https://img.shields.io/badge/License-MIT-2dd4a4.svg)](LICENSE)
[![Live demo](https://img.shields.io/badge/live-MarketLens-2dd4a4.svg)](https://marketlens-rust.vercel.app)

MarketLens is a compact, provider-neutral market intelligence terminal focused on deterministic quantitative context rather than execution or investment recommendations. It combines normalized market data, tested statistical analytics, an evidence-backed ten-rule insight engine, and a dense React workspace.

Its mission is to make transparent, terminal-grade market context available to people who do not have access to expensive professional data terminals. [Open the live demo](https://marketlens-rust.vercel.app).

The application runs without credentials. Its default provider generates a deterministic synthetic history containing a normal regime, volatility expansion, drawdown, volume anomaly, correlation breakdown, extreme return, and opening gap. Every synthetic observation is labeled `simulated` in the API and UI.

> MarketLens is for research and educational use only. It is not investment advice, does not predict returns, and does not support trading or order submission.

## What is implemented

- Market overview with live US index, commodity, and duration ETF proxies when composite mode is enabled
- Explicit unsupported states for breadth or provider capabilities that do not exist
- Debounced, keyboard-operable instrument search
- Quote header with provider, observation time, exchange timezone, data class, cache age, and stale status
- Daily candlestick chart with volume, MA20, MA50, and 1M–5Y ranges
- Drawdown, realized-volatility, and benchmark-relative performance charts
- Local-storage watchlist with add, remove, reorder, REST fallback polling, and deep links
- One shared Alpaca IEX WebSocket connection, fanned out by FastAPI to the watchlist and active security
- Ten deterministic quantitative insights, each with evidence, direction, window, severity, strength, timestamp, and data quality
- Normalized Alpaca news merged with official Federal Reserve releases and optional SEC EDGAR filings
- Primary-source labels, source diversity, deduplication, caching, and isolated news-source failures
- Mock, Tiingo, Alpaca, composite Tiingo + Alpaca, and Alpha Vantage adapters behind one protocol
- Quote memory cache, Parquet history cache, and derived-result memoization
- Stable FastAPI error envelopes and structured JSON logs
- OpenAPI-generated frontend types
- Unit, statistical-invariant, provider, WebSocket, integration, and critical UI-state tests
- Docker Compose, health checks, Make targets, and GitHub Actions

## Architecture

```mermaid
flowchart LR
    UI[React / TanStack Query] -->|typed REST| API[FastAPI routes]
    UI <-->|normalized quote WebSocket| WS[FastAPI stream gateway]
    WS <-->|one authenticated IEX stream| AWS[Alpaca WebSocket]
    API --> COORD[Analytics + insight services]
    API --> PROVIDER[MarketDataProvider protocol]
    PROVIDER --> MOCK[Deterministic mock]
    PROVIDER --> COMPOSITE[Composite adapter]
    COMPOSITE --> TIINGO[Tiingo adjusted history]
    COMPOSITE --> ALPACA[Alpaca IEX REST + news]
    PROVIDER --> AV[Alpha Vantage adapter]
    PROVIDER --> QC[Quote memory cache]
    PROVIDER --> HC[Parquet history cache]
    API --> NEWS[News merge service]
    NEWS --> FED[Federal Reserve RSS]
    NEWS --> SEC[SEC submissions API]
    COORD --> POLARS[Polars / NumPy analytics]
    COORD --> RULES[Typed insight rules]
    COORD --> CC[Derived-result TTL cache]
    POLARS --> RULES
```

The dependency direction is intentional: domain models, analytics, and insight rules have no FastAPI dependency. Provider adapters normalize external fields before quantitative code sees them. Routes only validate parameters, select dependencies, map errors, and serialize typed responses.

### Repository layout

```text
apps/api/                 FastAPI application, routes, settings, schemas
apps/web/                 React/Vite client and generated OpenAPI types
packages/marketlens/data  Normalized models, provider protocol, adapters, caches
packages/marketlens/analytics
                          Returns, volatility, drawdown, momentum, volume,
                          beta, correlation, percentiles, orchestration
packages/marketlens/insights
                          Typed thresholds, severity, insight engine
packages/marketlens/news  Provider/primary-source normalization and merge
packages/marketlens/streaming
                          Alpaca upstream connection and browser-safe messages
tests/unit/               Formula tests and statistical invariants
tests/integration/        Provider/cache/service/API flows
scripts/                  OpenAPI export
```

## Major technical decisions

1. **Daily bars are the MVP common denominator.** The default provider supports only `1d`; invalid intraday requests fail explicitly. This prevents the client from treating unsupported daily data as intraday.
2. **Mock-first delivery.** The complete demo and all tests are independent of third-party uptime and credentials.
3. **Composite mode separates concerns.** Tiingo supplies ten years of split- and dividend-adjusted daily history plus metadata; Alpaca supplies current IEX snapshots, trades, quotes, and news. Each response keeps its real source label.
4. **Streaming is server mediated.** Browsers connect only to MarketLens. One authenticated upstream Alpaca connection is dynamically subscribed and fanned out to bounded per-client queues; credentials never cross the API boundary.
5. **Primary sources are scanned, not copied.** The news service reads the official Federal Reserve RSS feed and, when a compliant User-Agent is configured, the SEC submissions API. It stores normalized metadata and canonical links rather than scraping or republishing article bodies.
6. **Adjusted close is preferred when present.** The mock supplies adjusted close, Tiingo supplies its adjusted close, and the free-compatible Alpha Vantage path uses raw close because Daily Adjusted is premium.
7. **Stale data is never silent.** Fresh cache hits become `cached` and retain their original observation time plus cache creation time and age. Expired values are not returned unless a caller explicitly opts into stale reads.
8. **Partial outages degrade locally.** A failed news source does not hide successful sources, and an interrupted live stream leaves REST quote polling available while the server reconnects with bounded backoff.
9. **Analytics are deterministic and provider-neutral.** All benchmark calculations use aligned daily returns. Beta never uses price levels.
10. **No LLM is involved.** Insight text is templated from verified calculated evidence. A future summarizer must consume the structured output and may not create metrics.

## Data status and provider configuration

The versioned [data and provenance contract](docs/data-provenance-contract.md) defines source IDs, capability and entitlement states, BYOK safety, cache-origin metadata, and the boundary between the MIT software license and third-party data rights. Its machine-readable form is available at `GET /api/v1/data-sources`.

Every quote and history response includes:

- stable source ID and canonical source URL
- provider name
- latest market observation timestamp
- `real_time`, `delayed`, `end_of_day`, `cached`, or `simulated` classification
- original classification when a response is cached
- exchange timezone
- cache creation time and age when cached
- stale and synthetic flags

Copy the environment template:

```bash
cp .env.example .env
```

The default requires no edits:

```dotenv
MARKETLENS_PROVIDER=mock
```

For the complete live dashboard, use Tiingo for adjusted history and Alpaca for IEX quotes, streaming, and news:

```dotenv
MARKETLENS_PROVIDER=composite
MARKETLENS_TIINGO_API_KEY=your_server_side_token
MARKETLENS_ALPACA_API_KEY=your_server_side_key
MARKETLENS_ALPACA_API_SECRET=your_server_side_secret
MARKETLENS_TIINGO_HISTORY_YEARS=10
MARKETLENS_ALPACA_STREAM_MAX_SYMBOLS=30
MARKETLENS_ALPACA_STREAM_MAX_CLIENTS=100
```

To use Tiingo for long adjusted EOD history and derived US equity quotes:

```dotenv
MARKETLENS_PROVIDER=tiingo
MARKETLENS_TIINGO_API_KEY=your_server_side_token
MARKETLENS_TIINGO_HISTORY_YEARS=10
MARKETLENS_TIINGO_MIN_QUOTE_CACHE_TTL_SECONDS=600
```

The minimum quote-cache TTL protects free-plan hourly request allowances from the UI's local polling. Cached responses preserve the original observation timestamp and expose their cache age. Set a lower minimum only when the selected Tiingo plan supports the resulting traffic.

To use Alpha Vantage instead:

```dotenv
MARKETLENS_PROVIDER=alpha_vantage
MARKETLENS_ALPHA_VANTAGE_API_KEY=your_server_side_key
```

Provider credentials remain in the API process and are never sent to the browser. Adapters use fixed provider base URLs; user-controlled URLs and paths are not accepted. Keep credentials in `.env`, which is ignored by Git.

### Primary-source news

The official [Federal Reserve press-release feed](https://www.federalreserve.gov/feeds/feeds.htm) is enabled by default and needs no key:

```dotenv
MARKETLENS_PRIMARY_NEWS_ENABLED=true
MARKETLENS_PRIMARY_NEWS_CACHE_TTL_SECONDS=300
```

SEC EDGAR filing events are optional. [SEC developer guidance](https://www.sec.gov/about/developer-resources) requires fair-access behavior and a descriptive User-Agent containing an application or organization name and contact information:

```dotenv
MARKETLENS_SEC_USER_AGENT=MarketLens/0.1 admin@example.com
```

The SEC adapter resolves tickers through the official exchange file, requests the company's submissions JSON, and surfaces material forms such as `8-K`, `10-Q`, `10-K`, `6-K`, `20-F`, and `DEF 14A`. Requests are serialized below ten per second and cached. Leave the value empty if you do not want to transmit a contact identifier to the SEC.

### Composite and Alpaca limitations

- Alpaca's free IEX feed covers one exchange and is not a consolidated US market tape. Quotes and stream status are labeled `Alpaca IEX` and the exchange field says `IEX single-exchange feed`.
- The gateway caps the upstream subscription at 30 unique symbols by default, limits connected browser clients, validates browser origins, drops oldest queued ticks under backpressure, and reconnects with bounded exponential backoff.
- The dashboard retains 20-second REST polling as a fallback. A live tick patches only an already-loaded quote, preserving its previous close and day fields from the REST snapshot.
- Alpaca news availability and redistribution rights depend on the account's entitlement. A provider article is linked to its original URL; MarketLens does not claim it as a primary source.

### Tiingo limitations

- The adapter targets US equities and ETFs. FX and direct market-breadth sections remain explicitly unsupported rather than mixing separate feed entitlements.
- Quotes use Tiingo's derived US equity value when an exchange-entitled last sale is unavailable and are labeled with Tiingo as the provider.
- News access is plan-dependent. An unentitled `403` becomes the existing explicit empty-news state and is remembered for the life of the API process.
- Tiingo's instrument-search endpoint is documented as beta. Results are restricted to active US instruments, deduplicated by symbol, and normalized before reaching the UI.
- Individual/free data is for internal use. A hosted public product needs an appropriate data license or a bring-your-own-token model under the provider's terms.

### Primary-news limitations

- Federal Reserve items are market-wide. A symbol request reads at most five Fed items, and source-diversity ranking reserves one visible slot when a release is available.
- SEC filings are symbol-specific and include recent submissions from the company's main submissions payload. Historical submission-file pagination is not yet ingested.
- Source failures are logged by source name without exposing upstream response bodies. If every source returns no items, the UI renders an explicit verified-news empty state.

### Alpha Vantage limitations

- The default global quote entitlement is end-of-day. Real-time and 15-minute delayed US quotes require the relevant premium entitlement, which this adapter does not claim or request.
- Free-compatible `TIME_SERIES_DAILY&outputsize=compact` provides roughly 100 raw daily observations. This is sufficient for several analytics but not the insight engine's 504-session return context; `/insights` will correctly return `insufficient_data` until a longer history is available.
- Full daily output and adjusted daily history are premium capabilities.
- The overview avoids a burst of per-symbol quote calls and marks unsupported external-provider sections unavailable; this respects practical rate limits.
- Provider rate-limit and availability messages are converted to stable API errors rather than exposed raw.

The full credential-free experience therefore uses the mock provider by design.

## Quantitative methodology

Prices are ordered and benchmark histories are inner-joined by timestamp before returns are calculated. Missing or unequal histories therefore contribute only genuinely aligned observations.

- **Simple return:** `P[t] / P[t-1] - 1`
- **Log return:** `ln(P[t] / P[t-1])`
- **Cumulative return:** compounded simple returns
- **Relative performance:** `(1 + asset cumulative) / (1 + benchmark cumulative) - 1`
- **Realized volatility:** sample standard deviation of daily returns multiplied by `sqrt(252)`
- **Drawdown:** price divided by its running maximum minus one
- **Beta:** covariance of asset and benchmark returns divided by benchmark return variance
- **Correlation:** Pearson correlation of aligned return observations
- **Historical percentile:** mid-rank empirical percentile against prior observations; the current observation is excluded
- **Volume z-score:** current volume against the preceding rolling sample mean and sample standard deviation; the current value is excluded from its baseline

Insufficient windows produce `null` series values or a stable `insufficient_data` response rather than padded estimates.

## Insight rules and thresholds

All defaults live in the immutable Pydantic `InsightRuleConfig`; they are not scattered magic constants.

| Rule | Evidence and default context |
|---|---|
| Abnormal daily return | Latest daily return percentile and empirical absolute exceedance frequency over 504 prior sessions |
| Volume spike | Latest volume z-score against 60 preceding sessions; percentile over 252 sessions |
| Volatility breakout | 20-day annualized volatility versus ten sessions earlier and its historical percentile; breakout ratio 1.35x |
| Distance from 52-week high | Latest close versus the maximum of 252 sessions; notable at 10%, high at 20%, extreme at 35% below |
| Drawdown | Current running-peak drawdown, duration, and worst drawdown inside the latest 252-session window |
| Momentum regime | 20- and 60-session returns; mixed signs are reported as possible acceleration/reversal, not a forecast |
| Moving-average crossover | MA20 relative to MA50 and whether a sign crossing occurred in the latest 20 sessions |
| Rolling beta change | 60-session return beta versus its value 20 sessions earlier; notable at an absolute 0.25 change |
| Rolling correlation change | 60-session return correlation versus 20 sessions earlier; notable at an absolute 0.20 change |
| Opening gap | Open versus previous adjusted close; 2% materiality threshold over the latest 20 sessions |

Severity is consistent across rules:

- **z-score:** notable at 2, high at 3, extreme at 4 standard deviations
- **two-sided percentile tail:** notable at 5%, high at 2.5%, extreme at 0.5%
- **magnitude rules:** documented per rule in `InsightRuleConfig` and the engine call

Strength is a bounded 0–100 deterministic transformation of percentile extremity, z-score, or observed magnitude. It is not a probability and not forecast confidence.

## Local development

Requirements: Python 3.12+, [uv](https://docs.astral.sh/uv/), Node.js 22+, and npm.

```bash
make install
make dev
```

Open:

- UI: <http://localhost:5173>
- API docs: <http://localhost:8000/docs>
- health: <http://localhost:8000/api/v1/health>

Individual processes:

```bash
make dev-api
make dev-web
```

Regenerate the committed OpenAPI schema and TypeScript declarations after changing backend response models:

```bash
make generate-types
```

## Tests and quality checks

```bash
make test
make lint
make typecheck
make build
```

Backend tests cover formulas, annualization, drawdown invariants, return alignment, beta scaling, volume z-scores, percentiles, gap detection, severity boundaries, deterministic fixtures, insufficient data, cache staleness, sanitized provider failures, Tiingo/Alpaca normalization, Fed/SEC parsing, source diversity, WebSocket routing/capacity, response schemas, and the full provider-to-insight path.

Frontend tests focus on critical error/retry, synthetic/stale-data labeling, unavailable and primary-source news states, and defensive live-tick cache updates rather than brittle snapshots.

## Docker

```bash
make docker-up
docker compose ps
curl http://localhost:5173/healthz
curl http://localhost:8000/api/v1/health
make docker-down
```

The web container serves the Vite build through nginx and proxies `/api` to the FastAPI service. The API container runs as a non-root user and stores Parquet history in a named volume.

## API surface

```text
GET /api/v1/health
GET /api/v1/data-sources
GET /api/v1/instruments/search?query=AAPL
GET /api/v1/instruments/{symbol}
GET /api/v1/profiles/{symbol}
GET /api/v1/market/overview
GET /api/v1/quotes/{symbol}
GET /api/v1/history/{symbol}?interval=1d&start=...&end=...
GET /api/v1/analytics/{symbol}?benchmark=SPY&window=252
GET /api/v1/insights/{symbol}?benchmark=SPY
GET /api/v1/news?symbol=AAPL&limit=20
GET /api/v1/events?symbol=AAPL&from=...&to=...&types=filing,news&limit=100
WS  /api/v1/stream/quotes?symbols=AAPL,MSFT,SPY
```

## Known biases and limitations

- Market data may be delayed, incomplete, rate-limited, or revised by its provider.
- Raw and adjusted price histories differ around splits and dividends; the provider status does not remove that analytical distinction.
- The synthetic universe and static overview symbols create survivorship and selection bias.
- Corporate actions are not modeled in the mock provider beyond using a continuous adjusted-like series.
- Short rolling windows make volatility, beta, and correlation estimates unstable.
- Provider symbol, exchange, timezone, asset-type, and currency conventions are inconsistent across markets.
- Inner-joining returns correctly handles missing dates but reduces the sample and may hide non-overlapping market sessions.
- The mock fixture is intentionally eventful so rules are demonstrable; it is not calibrated to the cross-sectional distribution of actual securities.
- There is no user authentication, portfolio accounting, alerting, brokerage connectivity, or execution. The WebSocket is a read-only market-data channel.
- Browser local storage is the only watchlist persistence.

## Roadmap

The ordered [product and engineering roadmap](ROADMAP.md) prioritizes:

1. benchmark-aware statistical context and auditable analysis snapshots;
2. batch watchlist intelligence and a multi-security comparison workspace;
3. reproducible event studies and documented factor exposure;
4. deterministic alerts, followed by release hardening.

Options analytics, forecast cones, portfolio domains, and LLM summaries remain explicitly deferred until their data, persistence, and provenance requirements are demonstrated.

## License and disclaimer

MarketLens is open-source software licensed under the [MIT License](LICENSE).

The software license does not grant rights to third-party market data. Review each provider's terms and exchange entitlements before deployment. MarketLens is a software demonstration for research and education and is not investment advice.
