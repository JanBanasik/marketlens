from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, model_validator

from marketlens.data.models import DataKind, SourceAvailability


class SourceAccessMode(StrEnum):
    PUBLIC = "public"
    BRING_YOUR_OWN_KEY = "bring_your_own_key"
    SIMULATED = "simulated"


class CredentialState(StrEnum):
    NOT_REQUIRED = "not_required"
    CONFIGURED = "configured"
    MISSING = "missing"


class EntitlementState(StrEnum):
    NOT_REQUIRED = "not_required"
    UNKNOWN = "unknown"
    ENTITLED = "entitled"
    UNENTITLED = "unentitled"


class UsagePolicy(StrEnum):
    MARKETLENS_LICENSE = "marketlens_license"
    PUBLIC_SOURCE_TERMS = "public_source_terms"
    PROVIDER_TERMS = "provider_terms"


class DataCapability(StrEnum):
    INSTRUMENT_SEARCH = "instrument_search"
    INSTRUMENT_METADATA = "instrument_metadata"
    COMPANY_PROFILE = "company_profile"
    QUOTES = "quotes"
    DAILY_HISTORY = "daily_history"
    MARKET_OVERVIEW = "market_overview"
    NEWS = "news"
    LIVE_QUOTES = "live_quotes"
    MACRO_RELEASES = "macro_releases"
    REGULATORY_FILINGS = "regulatory_filings"
    UNIFIED_EVENTS = "unified_events"


class SourceCapability(BaseModel):
    model_config = ConfigDict(frozen=True)

    capability: DataCapability
    availability: SourceAvailability
    data_kinds: list[DataKind] = Field(default_factory=list)
    note: str | None = None


class DataSourceManifest(BaseModel):
    model_config = ConfigDict(frozen=True)

    source_id: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]{0,63}$")
    name: str
    homepage_url: HttpUrl
    terms_url: HttpUrl
    access_mode: SourceAccessMode
    usage_policy: UsagePolicy
    enabled: bool
    configured: bool
    credential_state: CredentialState
    entitlement_state: EntitlementState
    configuration_environment_variables: list[str] = Field(default_factory=list)
    capabilities: list[SourceCapability]
    notes: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def capabilities_are_complete_and_unique(self) -> "DataSourceManifest":
        declared = [item.capability for item in self.capabilities]
        if len(declared) != len(set(declared)):
            raise ValueError("Source capabilities must be unique")
        if set(declared) != set(DataCapability):
            raise ValueError("Source manifest must declare every capability")
        return self


class ProvenanceContract(BaseModel):
    model_config = ConfigDict(frozen=True)

    contract_version: Literal["1.1.0"] = "1.1.0"
    credential_policy: Literal["server_only"] = "server_only"
    active_provider: str
    sources: list[DataSourceManifest]
