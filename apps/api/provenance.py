from collections.abc import Mapping

from marketlens.data.models import DataKind, SourceAvailability
from marketlens.data.provenance import (
    CredentialState,
    DataCapability,
    DataSourceManifest,
    EntitlementState,
    ProvenanceContract,
    SourceAccessMode,
    SourceCapability,
    UsagePolicy,
)

from apps.api.settings import Settings

_Kinds = tuple[DataKind, ...]


def _capabilities(
    supported: Mapping[DataCapability, _Kinds],
    *,
    configured: bool,
    enabled: bool,
    entitlement_unknown: frozenset[DataCapability] = frozenset(),
    notes: Mapping[DataCapability, str] | None = None,
) -> list[SourceCapability]:
    capability_notes = notes or {}
    result: list[SourceCapability] = []
    for capability in DataCapability:
        if capability not in supported:
            availability = SourceAvailability.UNSUPPORTED
        elif not configured:
            availability = SourceAvailability.UNCONFIGURED
        elif not enabled:
            availability = SourceAvailability.DISABLED
        elif capability in entitlement_unknown:
            availability = SourceAvailability.ENTITLEMENT_UNKNOWN
        else:
            availability = SourceAvailability.AVAILABLE
        result.append(
            SourceCapability(
                capability=capability,
                availability=availability,
                data_kinds=list(supported.get(capability, ())),
                note=capability_notes.get(capability),
            )
        )
    return result


def _byok_states(configured: bool) -> tuple[CredentialState, EntitlementState]:
    credential = CredentialState.CONFIGURED if configured else CredentialState.MISSING
    return credential, EntitlementState.UNKNOWN


def build_provenance_contract(settings: Settings) -> ProvenanceContract:
    mock_enabled = settings.provider == "mock"
    tiingo_enabled = settings.provider in {"tiingo", "composite"}
    alpaca_enabled = settings.provider == "composite"
    alpha_vantage_enabled = settings.provider == "alpha_vantage"
    fed_enabled = settings.primary_news_enabled
    sec_configured = bool(settings.sec_user_agent)
    sec_enabled = fed_enabled and sec_configured

    tiingo_configured = bool(settings.tiingo_api_key)
    alpaca_configured = bool(settings.alpaca_api_key and settings.alpaca_api_secret)
    alpha_vantage_configured = bool(settings.alpha_vantage_api_key)
    tiingo_credentials, tiingo_entitlement = _byok_states(tiingo_configured)
    alpaca_credentials, alpaca_entitlement = _byok_states(alpaca_configured)
    alpha_credentials, alpha_entitlement = _byok_states(alpha_vantage_configured)

    simulated = (DataKind.SIMULATED,)
    real_time = (DataKind.REAL_TIME,)
    delayed = (DataKind.DELAYED,)
    end_of_day = (DataKind.END_OF_DAY,)

    sources = [
        DataSourceManifest(
            source_id="marketlens_mock",
            name="MarketLens Synthetic",
            homepage_url="https://github.com/JanBanasik/marketlens",
            terms_url="https://github.com/JanBanasik/marketlens/blob/main/LICENSE",
            access_mode=SourceAccessMode.SIMULATED,
            usage_policy=UsagePolicy.MARKETLENS_LICENSE,
            enabled=mock_enabled,
            configured=True,
            credential_state=CredentialState.NOT_REQUIRED,
            entitlement_state=EntitlementState.NOT_REQUIRED,
            capabilities=_capabilities(
                {
                    DataCapability.INSTRUMENT_SEARCH: simulated,
                    DataCapability.INSTRUMENT_METADATA: simulated,
                    DataCapability.COMPANY_PROFILE: simulated,
                    DataCapability.QUOTES: simulated,
                    DataCapability.DAILY_HISTORY: simulated,
                    DataCapability.MARKET_OVERVIEW: simulated,
                    DataCapability.UNIFIED_EVENTS: simulated,
                },
                configured=True,
                enabled=mock_enabled,
            ),
            notes=["Deterministic demonstration data; never presented as observed market data."],
        ),
        DataSourceManifest(
            source_id="tiingo",
            name="Tiingo",
            homepage_url="https://www.tiingo.com/",
            terms_url="https://api.tiingo.com/tos/",
            access_mode=SourceAccessMode.BRING_YOUR_OWN_KEY,
            usage_policy=UsagePolicy.PROVIDER_TERMS,
            enabled=tiingo_enabled,
            configured=tiingo_configured,
            credential_state=tiingo_credentials,
            entitlement_state=tiingo_entitlement,
            configuration_environment_variables=["MARKETLENS_TIINGO_API_KEY"],
            capabilities=_capabilities(
                {
                    DataCapability.INSTRUMENT_SEARCH: end_of_day,
                    DataCapability.INSTRUMENT_METADATA: end_of_day,
                    DataCapability.COMPANY_PROFILE: end_of_day,
                    DataCapability.QUOTES: real_time,
                    DataCapability.DAILY_HISTORY: end_of_day,
                    DataCapability.MARKET_OVERVIEW: real_time,
                    DataCapability.NEWS: (),
                    DataCapability.UNIFIED_EVENTS: delayed,
                },
                configured=tiingo_configured,
                enabled=tiingo_enabled,
                entitlement_unknown=frozenset({DataCapability.NEWS, DataCapability.UNIFIED_EVENTS}),
                notes={
                    DataCapability.QUOTES: (
                        "Derived or exchange-entitled quote availability depends on the account."
                    ),
                    DataCapability.NEWS: "News availability depends on the configured Tiingo plan.",
                },
            ),
            notes=[
                "Caching, public display, persistence, and redistribution remain subject "
                "to Tiingo terms."
            ],
        ),
        DataSourceManifest(
            source_id="alpaca",
            name="Alpaca IEX and News",
            homepage_url="https://alpaca.markets/data",
            terms_url="https://files.alpaca.markets/disclosures/library/TermsAndConditions.pdf",
            access_mode=SourceAccessMode.BRING_YOUR_OWN_KEY,
            usage_policy=UsagePolicy.PROVIDER_TERMS,
            enabled=alpaca_enabled,
            configured=alpaca_configured,
            credential_state=alpaca_credentials,
            entitlement_state=alpaca_entitlement,
            configuration_environment_variables=[
                "MARKETLENS_ALPACA_API_KEY",
                "MARKETLENS_ALPACA_API_SECRET",
            ],
            capabilities=_capabilities(
                {
                    DataCapability.QUOTES: real_time,
                    DataCapability.MARKET_OVERVIEW: real_time,
                    DataCapability.NEWS: (),
                    DataCapability.LIVE_QUOTES: real_time,
                    DataCapability.UNIFIED_EVENTS: delayed,
                },
                configured=alpaca_configured,
                enabled=alpaca_enabled,
                entitlement_unknown=frozenset({DataCapability.NEWS, DataCapability.UNIFIED_EVENTS}),
                notes={
                    DataCapability.QUOTES: (
                        "The configured free-compatible feed is IEX, not the consolidated US tape."
                    ),
                    DataCapability.LIVE_QUOTES: "The stream contains IEX trades and quotes only.",
                },
            ),
            notes=[
                "Display and redistribution rights depend on the account and applicable "
                "market-data agreements."
            ],
        ),
        DataSourceManifest(
            source_id="alpha_vantage",
            name="Alpha Vantage",
            homepage_url="https://www.alphavantage.co/",
            terms_url="https://www.alphavantage.co/terms_of_service/",
            access_mode=SourceAccessMode.BRING_YOUR_OWN_KEY,
            usage_policy=UsagePolicy.PROVIDER_TERMS,
            enabled=alpha_vantage_enabled,
            configured=alpha_vantage_configured,
            credential_state=alpha_credentials,
            entitlement_state=alpha_entitlement,
            configuration_environment_variables=["MARKETLENS_ALPHA_VANTAGE_API_KEY"],
            capabilities=_capabilities(
                {
                    DataCapability.INSTRUMENT_SEARCH: end_of_day,
                    DataCapability.INSTRUMENT_METADATA: end_of_day,
                    DataCapability.COMPANY_PROFILE: end_of_day,
                    DataCapability.QUOTES: end_of_day,
                    DataCapability.DAILY_HISTORY: end_of_day,
                    DataCapability.MARKET_OVERVIEW: end_of_day,
                    DataCapability.NEWS: (),
                    DataCapability.UNIFIED_EVENTS: delayed,
                },
                configured=alpha_vantage_configured,
                enabled=alpha_vantage_enabled,
                entitlement_unknown=frozenset({DataCapability.NEWS, DataCapability.UNIFIED_EVENTS}),
            ),
            notes=[
                "Endpoint availability and usage rights depend on the configured Alpha "
                "Vantage plan."
            ],
        ),
        DataSourceManifest(
            source_id="federal_reserve",
            name="Federal Reserve",
            homepage_url="https://www.federalreserve.gov/feeds/feeds.htm",
            terms_url="https://www.federalreserve.gov/aboutthefed/website-linking-policies.htm",
            access_mode=SourceAccessMode.PUBLIC,
            usage_policy=UsagePolicy.PUBLIC_SOURCE_TERMS,
            enabled=fed_enabled,
            configured=True,
            credential_state=CredentialState.NOT_REQUIRED,
            entitlement_state=EntitlementState.NOT_REQUIRED,
            configuration_environment_variables=["MARKETLENS_PRIMARY_NEWS_ENABLED"],
            capabilities=_capabilities(
                {
                    DataCapability.NEWS: (),
                    DataCapability.MACRO_RELEASES: (),
                    DataCapability.UNIFIED_EVENTS: delayed,
                },
                configured=True,
                enabled=fed_enabled,
            ),
            notes=[
                "MarketLens stores normalized metadata and canonical links, not republished "
                "article bodies."
            ],
        ),
        DataSourceManifest(
            source_id="sec_edgar",
            name="SEC EDGAR",
            homepage_url="https://data.sec.gov/",
            terms_url="https://www.sec.gov/about/developer-resources",
            access_mode=SourceAccessMode.PUBLIC,
            usage_policy=UsagePolicy.PUBLIC_SOURCE_TERMS,
            enabled=sec_enabled,
            configured=sec_configured,
            credential_state=CredentialState.NOT_REQUIRED,
            entitlement_state=EntitlementState.NOT_REQUIRED,
            configuration_environment_variables=["MARKETLENS_SEC_USER_AGENT"],
            capabilities=_capabilities(
                {
                    DataCapability.NEWS: (),
                    DataCapability.REGULATORY_FILINGS: (),
                    DataCapability.UNIFIED_EVENTS: delayed,
                },
                configured=sec_configured,
                enabled=sec_enabled,
            ),
            notes=[
                "Automated access requires a descriptive User-Agent and SEC fair-access behavior."
            ],
        ),
    ]
    return ProvenanceContract(active_provider=settings.provider, sources=sources)
