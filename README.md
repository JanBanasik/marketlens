# MarketLens

[![License: MIT](https://img.shields.io/badge/License-MIT-2dd4a4.svg)](LICENSE)

MarketLens is a compact, provider-neutral market intelligence terminal focused on deterministic quantitative context rather than execution or investment recommendations. It combines normalized market data, tested statistical analytics, an evidence-backed ten-rule insight engine, and a dense React workspace.

The application runs without credentials. Its default provider generates a deterministic synthetic history containing a normal regime, volatility expansion, drawdown, volume anomaly, correlation breakdown, extreme return, and opening gap. Every synthetic observation is labeled `simulated` in the API and UI.

> MarketLens is for research and educational use only. It is not investment advice, does not predict returns, and does not support trading or order submission.

## Screenshots

<!-- Add current screenshots after deploying the local or hosted build. -->

- `docs/screenshots/overview.png` — market overview placeholder
- `docs/screenshots/security.png` — security analytics workspace placeholder

## What is implemented

- Market overview with synthetic index, FX, commodity, and duration proxies
- Explicit unsupported states for breadth or provider capabilities that do not exist
- Debounced, keyboard-operable instrument search
- Quote header with provider, observation time, exchange timezone, data class, cache age, and stale status
- Daily candlestick chart with volume, MA20, MA50, and 1M–5Y ranges
- Drawdown, realized-volatility, and benchmark-relative performance charts
- Local-storage watchlist with add, remove, reorder, quote polling, and deep links
- Ten deterministic quantitative insights, each with evidence, direction, window, severity, strength, timestamp, and data quality
- Normalized provider news with an explicit empty state; the mock provider never invents headlines
- Mock and Alpha Vantage providers behind one protocol
- Quote memory cache, Parquet history cache, and derived-result memoization
- Stable FastAPI error envelopes and structured JSON logs
- OpenAPI-generated frontend types
- Unit, statistical-invariant, integration, and critical UI-state tests
- Docker Compose, health checks, Make targets, and GitHub Actions

## Architecture

```mermaid
flowchart LR
    UI[React / TanStack Query] -->|typed REST| API[FastAPI routes]
    API --> COORD[Analytics + insight services]
    API --> PROVIDER[MarketDataProvider protocol]
    PROVIDER --> MOCK[Deterministic mock]
    PROVIDER --> AV[Alpha Vantage adapter]
    PROVIDER --> QC[Quote memory cache]
    PROVIDER --> HC[Parquet history cache]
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
tests/unit/               Formula tests and statistical invariants
tests/integration/        Provider/cache/service/API flows
scripts/                  OpenAPI export
```

## Major technical decisions

1. **Daily bars are the MVP common denominator.** The default provider supports only `1d`; invalid intraday requests fail explicitly. This prevents the client from treating unsupported daily data as intraday.
2. **Mock-first delivery.** The complete demo and all tests are independent of third-party uptime and credentials.
3. **Alpha Vantage is opt-in.** It has documented symbol search, global quote, daily OHLCV, company overview, and market-news endpoints. Default free quote responses are treated as end-of-day—not real-time. The adapter uses compact, raw daily history to remain free-key compatible.
4. **Adjusted close is preferred when present.** The mock supplies adjusted close. The free-compatible Alpha Vantage path uses raw close because Daily Adjusted is premium.
5. **Stale data is never silent.** Fresh cache hits become `cached` and retain their original observation time plus cache creation time and age. Expired values are not returned unless a caller explicitly opts into stale reads.
6. **Analytics are deterministic and provider-neutral.** All benchmark calculations use aligned daily returns. Beta never uses price levels.
7. **No LLM is involved.** Insight text is templated from verified calculated evidence. A future summarizer must consume the structured output and may not create metrics.

## Data status and provider configuration

Every quote and history response includes:

- provider name
- latest market observation timestamp
- `real_time`, `delayed`, `end_of_day`, `cached`, or `simulated` classification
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

To use Alpha Vantage:

```dotenv
MARKETLENS_PROVIDER=alpha_vantage
MARKETLENS_ALPHA_VANTAGE_API_KEY=your_server_side_key
```

The key remains in the API process and is never sent to the browser. The adapter uses a fixed provider base URL; user-controlled URLs and paths are not accepted.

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

Backend tests cover formulas, annualization, drawdown invariants, return alignment, beta scaling, volume z-scores, percentiles, gap detection, severity boundaries, deterministic fixtures, insufficient data, cache staleness, sanitized provider failures, response schemas, and the full provider-to-insight path.

Frontend tests focus on critical error/retry, synthetic-data labeling, stale-cache labeling, and unavailable-news states rather than brittle snapshots.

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
GET /api/v1/instruments/search?query=AAPL
GET /api/v1/instruments/{symbol}
GET /api/v1/profiles/{symbol}
GET /api/v1/market/overview
GET /api/v1/quotes/{symbol}
GET /api/v1/history/{symbol}?interval=1d&start=...&end=...
GET /api/v1/analytics/{symbol}?benchmark=SPY&window=252
GET /api/v1/insights/{symbol}?benchmark=SPY
GET /api/v1/news?symbol=AAPL&limit=20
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
- There is no authentication, portfolio accounting, alerting, streaming, brokerage connectivity, or execution.
- Browser local storage is the only watchlist persistence.

## Roadmap

- Provider-supported WebSocket streaming with the same normalized status model
- Portfolio and alert domains without coupling them to execution
- Event studies, earnings context, factors, options analytics via OptionForge, forecast cones, and volatility surfaces
- Longer licensed adjusted histories and corporate-action normalization
- LLM summaries constrained to the structured insight payload, with metric provenance and no independent calculation

## License and disclaimer

MarketLens is open-source software licensed under the [MIT License](LICENSE).

The software license does not grant rights to third-party market data. Review each provider's terms and exchange entitlements before deployment. MarketLens is a software demonstration for research and education and is not investment advice.
