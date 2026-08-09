# MarketLens product and engineering roadmap

_Planning baseline: 9 August 2026_

This roadmap turns MarketLens from a strong single-security research dashboard into a coherent quantitative research workspace. It is ordered by dependency and user value, not by novelty. Dates are intentionally omitted until capacity is committed; milestone sizes are relative estimates for one experienced full-stack engineer.

## Product direction

MarketLens should help a researcher answer four questions quickly and defensibly:

1. What changed in the market or this instrument?
2. Is the observation statistically unusual?
3. How does it compare with a relevant benchmark or peer?
4. Which verified event or data change may deserve investigation?

It should not predict prices, recommend trades, or hide data limitations. New features must preserve provider neutrality and keep calculations in the quantitative layer rather than in UI components or generated text.

## Prioritization rules

Work is ranked using these principles:

- **Trust before breadth.** Observation times, adjustment mode, sample boundaries, source health, and stale state must be explicit before adding more analytics.
- **Batch before scale.** Watchlist and comparison workflows need bounded batch APIs; the browser must not create an N+1 provider-call pattern.
- **Research workflow before model count.** A few connected tools are more valuable than many isolated indicators.
- **Deterministic before generative.** Every number must be reproducible from normalized input data and versioned configuration.
- **Provider capability before UI promise.** Unsupported coverage remains visible and is never filled with synthetic or inferred live values.
- **Measure before infrastructure.** No queue, distributed cache, scheduler, or database is added until a milestone demonstrates the requirement.

## Current baseline

The deployed application already provides:

- normalized mock and external-provider market data with explicit provenance;
- quote polling plus an Alpaca IEX live-stream path;
- daily OHLCV, moving averages, drawdown, volatility, and relative-performance charts;
- ten tested deterministic insight rules;
- a local watchlist, symbol search, overview, normalized news, and primary-source events;
- memory, Parquet, and derived-computation caching;
- OpenAPI-generated frontend types, Docker, CI, and production deployment.

The current working tree adds URL-backed SPY, QQQ, IWM, and DIA benchmark selection plus a compact statistical-context panel. That is the first item to ship.

## Milestone sequence

| Milestone | Outcome | Size | Priority |
|---|---|---:|---:|
| 0.2.1 | Benchmark-aware analysis context shipped | S | P0 |
| 0.3 | Coherent, auditable data snapshots | M | P0 |
| 0.4 | Watchlist intelligence without N+1 requests | M | P1 |
| 0.5 | Multi-security comparison workspace | L | P1 |
| 0.6 | Reproducible event studies | L | P1 |
| 0.7 | Factor exposure and attribution | L | P2 |
| 0.8 | Deterministic alerts with explicit delivery limits | M–L | P2 |
| 1.0 | Reliability, accessibility, and release hardening | M | P1 |

## 0.2.1 — Benchmark-aware analysis context

**Goal:** make the quantitative data already calculated by MarketLens easier to inspect and compare.

Scope:

- ship the URL-backed SPY, QQQ, IWM, and DIA benchmark selector;
- update analytics and insights from the same benchmark choice;
- expose momentum horizons, moving-average distances, maximum drawdown, drawdown duration, volatility percentile, empirical comparable-move frequency, relative return, and beta/correlation changes;
- preserve benchmark state through browser history and security navigation;
- keep the panel usable on a 390-pixel viewport.

Acceptance criteria:

- the selected benchmark appears in the URL and both quantitative API requests;
- charts, statistical context, and insight evidence agree on the benchmark;
- unsupported URL values safely fall back to SPY;
- unit, component, build, and browser checks pass;
- the change is reviewed, merged, deployed, and documented in the README.

## 0.3 — Data trust and snapshot coherence

**Goal:** let a user prove exactly which observations produced every displayed metric.

Scope:

- add a provider-neutral analysis metadata model containing calculation version, sample start/end, asset observation time, benchmark observation time, aligned observation count, interval, and adjusted/raw price mode;
- generate a stable input fingerprint for history-derived analytics and insights;
- expose the same fingerprint in analytics and insight responses so the UI can detect mismatched panels;
- invalidate derived queries when the underlying daily-bar fingerprint changes, not merely when an arbitrary timer expires;
- add a compact data-health drawer showing active sources, capability/entitlement state, last successful observation, cache age, and partial outages;
- clarify when a live quote is newer than the daily history used for analytics;
- add CSV export for the currently displayed normalized daily series and its provenance metadata.

Acceptance criteria:

- a user can identify source, sample period, adjustment mode, and calculation version for an insight;
- analytics and insights with different input fingerprints are never presented as one coherent snapshot;
- quote freshness and analytics freshness are displayed separately;
- cached and partial responses remain explicit;
- provider and cache tests cover mismatched observation times, revised bars, and stale data.

Why this comes next: comparison, event studies, and alerts all become misleading if their input boundaries are ambiguous.

## 0.4 — Watchlist intelligence

**Goal:** turn the watchlist from a quote list into a compact research queue.

Scope:

- introduce a bounded batch research-snapshot endpoint for up to 30 validated symbols;
- return per-symbol quote status, daily return, volatility regime, drawdown, 52-week position, volume anomaly, top insight severity, and independent error state;
- deduplicate provider/history requests and cap concurrency inside the service layer;
- add sortable watchlist columns, compact filters, and a “needs attention” view;
- retain local-storage ordering and preferences without adding authentication;
- refresh the batch only when visible and use source-aware stale times.

Acceptance criteria:

- opening the watchlist makes one bounded API request rather than one analytics request per symbol;
- one failed symbol does not fail the batch;
- sorting and filtering work from keyboard and mobile layouts remain usable;
- every value retains its own observation and data-quality status;
- controlled synthetic fixtures demonstrate normal, volatility, drawdown, volume, gap, and correlation cases.

## 0.5 — Multi-security comparison workspace

**Goal:** compare instruments on common data and statistical footing.

Scope:

- compare two to four equities or ETFs with the selection encoded in the URL;
- normalize performance to a common starting value after inner-joining valid sessions;
- show relative return, rolling volatility, rolling correlation, beta, drawdown, and a return-correlation matrix;
- support a shared benchmark and date range;
- surface lost observations caused by unequal histories;
- reject or clearly segment unsupported cross-currency comparisons until FX normalization exists.

Acceptance criteria:

- all displayed comparisons use aligned return observations rather than price levels;
- the UI reports common sample start/end and aligned count;
- identical series produce the expected beta/correlation invariants;
- missing dates, short histories, and partial provider failures have explicit states;
- no multi-year intraday payload is introduced.

## 0.6 — Event studies

**Goal:** quantify price behavior around verified events without implying causality.

Initial event classes:

- earnings announcements from a documented provider;
- SEC material filings already normalized by MarketLens;
- Federal Reserve policy releases;
- large gaps and volatility breaks detected internally.

Scope:

- calculate benchmark-adjusted abnormal returns and cumulative abnormal returns over configurable pre/post windows;
- compare an event with prior events of the same verified class;
- report sample size, median path, percentile band, missing-session handling, and event timestamp/source;
- add an on-demand event-study view before committing to a persistent event archive;
- document that association around an event is not evidence of causation.

Acceptance criteria:

- event time, market session assignment, benchmark, and window are reproducible;
- calculations use adjusted aligned returns and deterministic configuration;
- small samples are clearly labeled and do not produce frequency claims;
- provider terms permit the selected event metadata use;
- tests cover before-open, during-session, after-close, weekend, and holiday events.

Storage gate: a persistent searchable archive should be designed only after retention requirements and a serverless-compatible durable store are selected. Local ephemeral files are not sufficient for production retention.

## 0.7 — Factor exposure and attribution

**Goal:** explain return behavior using documented systematic factors.

Scope:

- select and document a legally usable, versioned factor dataset;
- calculate rolling market and style-factor exposures from aligned returns;
- report coefficient estimates, standard errors, explanatory power, sample period, and missing observations;
- add cumulative factor attribution and residual-return views;
- keep factor estimates separate from cross-sectional ranking until a survivorship-aware universe exists.

Acceptance criteria:

- factor definitions, frequency, source, and update time are visible;
- estimates never use price levels or silently mix frequencies;
- short or ill-conditioned samples fail explicitly;
- regression invariants and controlled synthetic exposures are tested;
- the UI does not frame exposure as a recommendation.

## 0.8 — Deterministic alerts

**Goal:** notify a researcher when an existing verified rule crosses a configured threshold.

Scope:

- define versioned alert rules using the same typed analytics and insight evidence;
- start with local saved definitions and in-app/browser notifications while the application is open;
- provide evaluation history containing input fingerprint, observed value, threshold, and data status;
- deduplicate repeated triggers and apply cooldowns;
- defer background delivery until persistence, identity, and scheduler requirements are explicit.

Acceptance criteria:

- alerts are reproducible and never based on generated prose;
- stale, simulated, and partial data can be included or excluded by rule;
- repeated polling does not create duplicate notifications;
- alert history explains why and when each rule fired.

## 1.0 — Release hardening

**Goal:** make the project credible as a maintained quantitative research tool.

Scope:

- accessibility review covering keyboard flow, focus management, chart alternatives, and contrast;
- browser tests for overview, search, watchlist, benchmark switching, provider degradation, and mobile layout;
- API latency and cache-hit instrumentation without logging secrets;
- bounded load tests for batch analytics and WebSocket fan-out;
- dependency and container security review;
- recovery documentation for provider outages and bad/revised market bars;
- public methodology/version changelog and stable API compatibility policy.

Acceptance criteria:

- CI enforces backend/frontend tests, lint, type checks, production build, container build, and critical browser smoke tests;
- target latency and error budgets are documented from measured production behavior;
- no endpoint silently changes metric semantics;
- release notes identify data-contract and methodology changes.

## Recommended next three pull requests

1. **Ship benchmark-aware statistical context.** Commit the current tested UI work, update the implemented-feature list, deploy, and smoke-test production.
2. **Add analysis snapshot metadata.** Introduce the backend model and fingerprints with API/schema tests before changing more UI.
3. **Build the batch watchlist snapshot.** Establish bounded service orchestration and partial-result semantics, then add sortable watchlist research columns.

These three changes create a clean foundation for the comparison workspace without introducing a database, background scheduler, or new provider dependency.

## Deferred and explicitly out of scope

The following remain unscheduled until a concrete use case and data-rights model exist:

- order execution, brokerage connectivity, and trading recommendations;
- high-frequency tick storage or full-depth order books;
- authentication, multi-user collaboration, subscriptions, and payments;
- portfolio accounting, tax reporting, and performance books of record;
- options surfaces or OptionForge integration;
- Monte Carlo cones and forecast distributions;
- LLM summaries.

An LLM summary may be considered only after snapshot metadata is complete. It must consume structured verified insights, cite their input fingerprint and methodology version, and must never calculate or invent a metric.

## Definition of done for every milestone

- business and quantitative logic remains independent of FastAPI and React;
- new thresholds use typed configuration and documented units;
- OpenAPI and generated frontend types stay synchronized;
- synthetic fixtures cover the new behavior without external credentials;
- unit, integration, frontend, lint, type-check, build, and relevant browser checks pass;
- provider status, timestamp, cache, and data-quality behavior remains visible;
- README, methodology, limitations, and this roadmap reflect what is actually shipped;
- production behavior is verified before a feature is marked complete.
