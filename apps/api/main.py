import re
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from marketlens import __version__
from marketlens.common.errors import (
    InstrumentNotFoundError,
    InsufficientDataError,
    InvalidIntervalError,
    MarketLensError,
    ProviderEntitlementError,
    ProviderRateLimitError,
    ProviderUnavailableError,
    StaleDataError,
)
from starlette.middleware.base import RequestResponseEndpoint
from starlette.responses import Response

from apps.api.dependencies import start_runtime_resources, stop_runtime_resources
from apps.api.routes import analytics, events, health, market, stream
from apps.api.schemas import ErrorResponse
from apps.api.settings import get_settings

logger = structlog.get_logger(__name__)
_REQUEST_ID = re.compile(r"^[A-Za-z0-9._:-]{1,128}$")


def configure_logging() -> None:
    settings = get_settings()
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(settings.log_level),
    )


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    configure_logging()
    logger.info("api_started", version=__version__, provider=get_settings().provider)
    await start_runtime_resources()
    try:
        yield
    finally:
        await stop_runtime_resources()
        logger.info("api_stopped")


def create_app() -> FastAPI:
    settings = get_settings()
    application = FastAPI(
        title="MarketLens API",
        version=__version__,
        description="Provider-neutral deterministic market analytics API",
        lifespan=lifespan,
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=False,
        allow_methods=["GET", "OPTIONS"],
        allow_headers=["Accept", "Content-Type", "X-Request-ID"],
    )

    @application.middleware("http")
    async def request_context(request: Request, call_next: RequestResponseEndpoint) -> Response:
        supplied_request_id = request.headers.get("X-Request-ID", "")
        request_id = (
            supplied_request_id if _REQUEST_ID.fullmatch(supplied_request_id) else str(uuid.uuid4())
        )
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(request_id=request_id, path=request.url.path)
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response

    error_mapping: dict[type[MarketLensError], tuple[int, str]] = {
        InstrumentNotFoundError: (404, "instrument_not_found"),
        ProviderUnavailableError: (503, "provider_unavailable"),
        ProviderRateLimitError: (429, "provider_rate_limit"),
        ProviderEntitlementError: (403, "provider_entitlement_required"),
        InsufficientDataError: (422, "insufficient_data"),
        InvalidIntervalError: (400, "invalid_interval"),
        StaleDataError: (409, "stale_data"),
    }

    @application.exception_handler(MarketLensError)
    async def domain_error_handler(request: Request, error: MarketLensError) -> JSONResponse:
        status, code = error_mapping.get(type(error), (500, "domain_error"))
        logger.warning("domain_error", code=code, detail=str(error), path=request.url.path)
        body = ErrorResponse(error={"code": code, "message": str(error), "context": {}})
        return JSONResponse(status_code=status, content=body.model_dump(mode="json"))

    application.include_router(health.router, prefix="/api/v1")
    application.include_router(market.router, prefix="/api/v1")
    application.include_router(events.router, prefix="/api/v1")
    application.include_router(analytics.router, prefix="/api/v1")
    application.include_router(stream.router, prefix="/api/v1")
    return application


app = create_app()
