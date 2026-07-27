from marketlens.data.models import DataKind, SourceAvailability
from marketlens.data.provenance import (
    CredentialState,
    DataCapability,
    DataSourceManifest,
    EntitlementState,
    SourceCapability,
)

from apps.api.provenance import build_provenance_contract
from apps.api.settings import Settings


def _capability(source: DataSourceManifest, capability: DataCapability) -> SourceCapability:
    return next(item for item in source.capabilities if item.capability is capability)


def test_contract_lists_every_source_and_capability_without_secret_values() -> None:
    settings = Settings(
        _env_file=None,
        provider="composite",
        tiingo_api_key="tiingo-test-secret",
        alpaca_api_key="alpaca-test-key",
        alpaca_api_secret="alpaca-test-secret",
        sec_user_agent="MarketLens test@example.com",
    )

    contract = build_provenance_contract(settings)
    sources = {source.source_id: source for source in contract.sources}
    serialized = contract.model_dump_json()

    assert contract.contract_version == "1.1.0"
    assert contract.credential_policy == "server_only"
    assert contract.active_provider == "composite"
    assert set(sources) == {
        "marketlens_mock",
        "tiingo",
        "alpaca",
        "alpha_vantage",
        "federal_reserve",
        "sec_edgar",
    }
    assert all(len(source.capabilities) == len(DataCapability) for source in sources.values())
    assert "tiingo-test-secret" not in serialized
    assert "alpaca-test-key" not in serialized
    assert "alpaca-test-secret" not in serialized

    assert sources["tiingo"].enabled is True
    assert sources["tiingo"].credential_state is CredentialState.CONFIGURED
    assert sources["tiingo"].entitlement_state is EntitlementState.UNKNOWN
    assert _capability(sources["tiingo"], DataCapability.DAILY_HISTORY).data_kinds == [
        DataKind.END_OF_DAY
    ]
    assert (
        _capability(sources["tiingo"], DataCapability.NEWS).availability
        is SourceAvailability.ENTITLEMENT_UNKNOWN
    )
    assert _capability(sources["alpaca"], DataCapability.LIVE_QUOTES).availability is (
        SourceAvailability.AVAILABLE
    )
    assert _capability(sources["alpaca"], DataCapability.UNIFIED_EVENTS).data_kinds == [
        DataKind.DELAYED
    ]


def test_contract_distinguishes_disabled_unconfigured_and_unsupported_sources() -> None:
    contract = build_provenance_contract(Settings(_env_file=None, provider="mock"))
    sources = {source.source_id: source for source in contract.sources}

    assert _capability(sources["marketlens_mock"], DataCapability.QUOTES).availability is (
        SourceAvailability.AVAILABLE
    )
    assert _capability(sources["marketlens_mock"], DataCapability.NEWS).availability is (
        SourceAvailability.UNSUPPORTED
    )
    assert _capability(sources["marketlens_mock"], DataCapability.UNIFIED_EVENTS).data_kinds == [
        DataKind.SIMULATED
    ]
    assert _capability(sources["tiingo"], DataCapability.QUOTES).availability is (
        SourceAvailability.UNCONFIGURED
    )
    assert _capability(sources["federal_reserve"], DataCapability.NEWS).availability is (
        SourceAvailability.AVAILABLE
    )
    assert _capability(sources["sec_edgar"], DataCapability.REGULATORY_FILINGS).availability is (
        SourceAvailability.UNCONFIGURED
    )


def test_availability_contract_includes_runtime_failure_and_entitlement_states() -> None:
    assert SourceAvailability.UNAVAILABLE.value == "unavailable"
    assert SourceAvailability.UNENTITLED.value == "unentitled"
