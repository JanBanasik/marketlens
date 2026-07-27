/**
 * Generated from openapi.json by scripts/generate_types.py.
 * Do not edit directly.
 */

export interface components {
  schemas: {
    "AnalyticsSnapshot": { "symbol": string; "benchmark": string; "observation_count": number; "latest_return": number | null; "latest_return_percentile": number | null; "comparable_move_frequency": number | null; "realized_volatility": number | null; "volatility_percentile": number | null; "current_drawdown": number; "maximum_drawdown": number; "drawdown_duration": number; "maximum_drawdown_duration": number; "distance_from_52_week_high": number | null; "momentum_returns": { [key: string]: number | null }; "moving_average_distance": { [key: string]: number | null }; "volume_zscore": number | null; "volume_percentile": number | null; "rolling_beta": number | null; "previous_beta": number | null; "rolling_correlation": number | null; "previous_correlation": number | null; "benchmark_relative_return": number | null; "drawdown_series"?: Array<components["schemas"]["TimeSeriesPoint"]>; "volatility_series"?: Array<components["schemas"]["TimeSeriesPoint"]>; "relative_performance_series"?: Array<components["schemas"]["TimeSeriesPoint"]>; "status": components["schemas"]["MarketDataStatus"]; }
    "AssetType": "equity" | "etf" | "index" | "fx" | "commodity" | "yield"
    "CompanyProfile": { "symbol": string; "name": string; "description"?: string | null; "sector"?: string | null; "industry"?: string | null; "website"?: string | null; "market_cap"?: number | null; "employees"?: number | null; "status": components["schemas"]["MarketDataStatus"]; }
    "CredentialState": "not_required" | "configured" | "missing"
    "DataCapability": "instrument_search" | "instrument_metadata" | "company_profile" | "quotes" | "daily_history" | "market_overview" | "news" | "live_quotes" | "macro_releases" | "regulatory_filings" | "unified_events"
    "DataKind": "real_time" | "delayed" | "end_of_day" | "cached" | "simulated"
    "DataQuality": "sufficient" | "limited" | "synthetic"
    "DataSourceManifest": { "source_id": string; "name": string; "homepage_url": string; "terms_url": string; "access_mode": components["schemas"]["SourceAccessMode"]; "usage_policy": components["schemas"]["UsagePolicy"]; "enabled": boolean; "configured": boolean; "credential_state": components["schemas"]["CredentialState"]; "entitlement_state": components["schemas"]["EntitlementState"]; "configuration_environment_variables"?: Array<string>; "capabilities": Array<components["schemas"]["SourceCapability"]>; "notes"?: Array<string>; }
    "EntitlementState": "not_required" | "unknown" | "entitled" | "unentitled"
    "EventCacheStatus": { "hit": boolean; "ttl_seconds": number; "created_at"?: string | null; "age_seconds"?: number; }
    "EventDataQuality": "primary_source" | "provider_reported" | "simulated"
    "EventImportance": "low" | "medium" | "high" | "critical"
    "EventProvenance": { "source_id": string; "source_url": string; "data_kind": components["schemas"]["DataKind"]; "quality": components["schemas"]["EventDataQuality"]; }
    "EventRateLimitPolicy": "none" | "provider_managed" | "five_minute_cache" | "sec_fair_access"
    "EventSourceState": "available" | "empty" | "rate_limited" | "unentitled" | "unavailable"
    "EventSourceStatus": { "source_id": string; "source_name": string; "state": components["schemas"]["EventSourceState"]; "event_count": number; "rate_limit_policy": components["schemas"]["EventRateLimitPolicy"]; }
    "HTTPValidationError": { "detail"?: Array<components["schemas"]["ValidationError"]>; }
    "HealthResponse": { "status": string; "service": string; "version": string; "provider": string; "environment": string; }
    "HistorySeries": { "symbol": string; "interval": string; "bars": Array<components["schemas"]["OHLCVBar"]>; "status": components["schemas"]["MarketDataStatus"]; }
    "InsightDirection": "positive" | "negative" | "neutral"
    "InsightResponse": { "symbol": string; "benchmark": string; "generated_at": string; "insights": Array<components["schemas"]["QuantitativeInsight"]>; }
    "InsightSeverity": "info" | "notable" | "high" | "extreme"
    "Instrument": { "symbol": string; "name": string; "exchange": string; "asset_type": components["schemas"]["AssetType"]; "currency": string; "timezone"?: string; "benchmark_symbol"?: string; }
    "InstrumentSearchResult": { "symbol": string; "name": string; "exchange": string; "asset_type": components["schemas"]["AssetType"]; "currency": string; "timezone"?: string; "benchmark_symbol"?: string; "match_score"?: number; }
    "MarketDataStatus": { "source_id": string; "source_url": string; "provider": string; "latest_observation": string; "data_kind": components["schemas"]["DataKind"]; "original_data_kind"?: components["schemas"]["DataKind"] | null; "availability"?: components["schemas"]["SourceAvailability"]; "exchange_timezone": string; "cache_created_at"?: string | null; "cache_age_seconds"?: number; "stale"?: boolean; "synthetic"?: boolean; }
    "MarketEvent": { "id": string; "event_type": components["schemas"]["MarketEventType"]; "title": string; "summary": string; "occurred_at": string; "published_at": string; "related_symbols"?: Array<string>; "importance": components["schemas"]["EventImportance"]; "source_name": string; "canonical_url": string; "provenance": components["schemas"]["EventProvenance"]; }
    "MarketEventResponse": { "events": Array<components["schemas"]["MarketEvent"]>; "sources": Array<components["schemas"]["EventSourceStatus"]>; "partial": boolean; "cache": components["schemas"]["EventCacheStatus"]; }
    "MarketEventType": "news" | "filing" | "central_bank" | "earnings" | "dividend" | "split" | "economic_release" | "analyst_action" | "corporate_action"
    "MarketMover": { "symbol": string; "name": string; "price": number; "percentage_change": number; }
    "MarketOverview": { "indices": components["schemas"]["MarketSection"]; "fx": components["schemas"]["MarketSection"]; "commodities": components["schemas"]["MarketSection"]; "yields": components["schemas"]["MarketSection"]; "breadth": components["schemas"]["MarketSection"]; "gainers": Array<components["schemas"]["MarketMover"]>; "losers": Array<components["schemas"]["MarketMover"]>; "risk_regime": string; "risk_score": number; "news": Array<components["schemas"]["NewsArticle"]>; "status": components["schemas"]["MarketDataStatus"]; }
    "MarketSection": { "name": string; "supported": boolean; "reason"?: string | null; "quotes"?: Array<components["schemas"]["Quote"]>; }
    "NewsArticle": { "id": string; "source_id": string; "title": string; "source": string; "published_at": string; "url": string; "summary"?: string | null; "related_symbols"?: Array<string>; }
    "NewsResponse": { "articles": Array<components["schemas"]["NewsArticle"]>; "available": boolean; "message"?: string | null; }
    "OHLCVBar": { "timestamp": string; "open": number; "high": number; "low": number; "close": number; "adjusted_close"?: number | null; "volume": number; }
    "ProvenanceContract": { "contract_version"?: string; "credential_policy"?: string; "active_provider": string; "sources": Array<components["schemas"]["DataSourceManifest"]>; }
    "QuantitativeInsight": { "insight_type": string; "headline": string; "explanation": string; "evidence": { [key: string]: number | number | string }; "historical_window": string; "severity": components["schemas"]["InsightSeverity"]; "direction": components["schemas"]["InsightDirection"]; "timestamp": string; "strength_score": number; "data_quality": components["schemas"]["DataQuality"]; }
    "Quote": { "symbol": string; "current_price": number; "absolute_change": number; "percentage_change": number; "open": number; "high": number; "low": number; "previous_close": number; "volume": number; "timestamp": string; "currency": string; "exchange": string; "status": components["schemas"]["MarketDataStatus"]; }
    "SourceAccessMode": "public" | "bring_your_own_key" | "simulated"
    "SourceAvailability": "available" | "unsupported" | "disabled" | "unconfigured" | "entitlement_unknown" | "unentitled" | "unavailable"
    "SourceCapability": { "capability": components["schemas"]["DataCapability"]; "availability": components["schemas"]["SourceAvailability"]; "data_kinds"?: Array<components["schemas"]["DataKind"]>; "note"?: string | null; }
    "TimeSeriesPoint": { "timestamp": string; "value": number | null; }
    "UsagePolicy": "marketlens_license" | "public_source_terms" | "provider_terms"
    "ValidationError": { "loc": Array<string | number>; "msg": string; "type": string; "input"?: unknown; "ctx"?: Record<string, unknown>; }
  }
}
