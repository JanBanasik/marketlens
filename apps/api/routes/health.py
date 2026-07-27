from typing import Annotated

from fastapi import APIRouter, Depends
from marketlens import __version__
from marketlens.data.provenance import ProvenanceContract
from marketlens.data.providers.base import MarketDataProvider

from apps.api.dependencies import get_provider
from apps.api.provenance import build_provenance_contract
from apps.api.schemas import HealthResponse
from apps.api.settings import get_settings

router = APIRouter(tags=["system"])


@router.get("/data-sources", response_model=ProvenanceContract)
async def data_sources() -> ProvenanceContract:
    return build_provenance_contract(get_settings())


@router.get("/health", response_model=HealthResponse)
async def health(
    provider: Annotated[MarketDataProvider, Depends(get_provider)],
) -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status="ok",
        service="marketlens-api",
        version=__version__,
        provider=provider.name,
        environment=settings.environment,
    )
