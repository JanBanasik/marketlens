from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from marketlens.data.providers.base import MarketDataProvider
from marketlens.events import EventService, MarketEventResponse, MarketEventType

from apps.api.dependencies import get_event_service, get_provider
from apps.api.routes.market import symbol_parameter

router = APIRouter(tags=["market events"])


def _timestamp_parameter(value: datetime | None, name: str) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None or value.utcoffset() is None:
        raise HTTPException(status_code=422, detail=f"{name} must include a timezone")
    return value.astimezone(UTC)


def _event_types_parameter(value: str | None) -> frozenset[MarketEventType] | None:
    if value is None:
        return None
    raw_types = [item.strip().lower() for item in value.split(",") if item.strip()]
    if not raw_types:
        raise HTTPException(status_code=422, detail="types must contain at least one event type")
    try:
        return frozenset(MarketEventType(item) for item in raw_types)
    except ValueError as error:
        valid = ", ".join(event_type.value for event_type in MarketEventType)
        raise HTTPException(
            status_code=422, detail=f"Invalid event type; expected: {valid}"
        ) from error


@router.get("/events", response_model=MarketEventResponse)
async def market_events(
    provider: Annotated[MarketDataProvider, Depends(get_provider)],
    service: Annotated[EventService, Depends(get_event_service)],
    symbol: Annotated[str | None, Query(min_length=1, max_length=15)] = None,
    from_: Annotated[datetime | None, Query(alias="from")] = None,
    to: datetime | None = None,
    types: Annotated[str | None, Query(max_length=240)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 100,
) -> MarketEventResponse:
    normalized_symbol = symbol_parameter(symbol) if symbol else None
    start = _timestamp_parameter(from_, "from")
    end = _timestamp_parameter(to, "to")
    if start is not None and end is not None and start > end:
        raise HTTPException(status_code=422, detail="from must not be later than to")
    return await service.latest(
        provider,
        symbol=normalized_symbol,
        start=start,
        end=end,
        event_types=_event_types_parameter(types),
        limit=limit,
    )
