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
    ProviderRateLimitError,
    ProviderUnavailableError,
    StaleDataError,
)
from starlette.middleware.base import RequestResponseEndpoint
from starlette.responses import Response

from apps.api.routes import analytics, health, market
from apps.api.schemas import ErrorResponse
from apps.api.settings import get_settings

logger = structlog.get_logger(__name__)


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
    yield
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
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "OPTIONS"],
        allow_headers=["Accept", "Content-Type", "X-Request-ID"],
    )

    @application.middleware("http")
    async def request_context(request: Request, call_next: RequestResponseEndpoint) -> Response:
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(request_id=request_id, path=request.url.path)
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response

    error_mapping: dict[type[MarketLensError], tuple[int, str]] = {
        InstrumentNotFoundError: (404, "instrument_not_found"),
        ProviderUnavailableError: (503, "provider_unavailable"),
        ProviderRateLimitError: (429, "provider_rate_limit"),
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
    application.include_router(analytics.router, prefix="/api/v1")
    return application


app = create_app()
