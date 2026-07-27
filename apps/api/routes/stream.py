import asyncio
import contextlib
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from marketlens.streaming import AlpacaQuoteStreamHub, StreamState, StreamStatus

from apps.api.dependencies import get_quote_stream_hub
from apps.api.settings import get_settings

router = APIRouter(tags=["live market stream"])


@router.websocket("/stream/quotes")
async def quote_stream(
    websocket: WebSocket,
    hub: Annotated[AlpacaQuoteStreamHub | None, Depends(get_quote_stream_hub)],
) -> None:
    origin = websocket.headers.get("origin")
    allowed_origins = get_settings().allowed_origins
    if origin and "*" not in allowed_origins and origin not in allowed_origins:
        await websocket.close(code=1008, reason="Origin is not allowed")
        return

    await websocket.accept()
    if hub is None:
        status = StreamStatus(
            state=StreamState.UNAVAILABLE,
            timestamp=datetime.now(UTC),
            message="Alpaca streaming is not configured",
        )
        await websocket.send_json(status.model_dump(mode="json"))
        await websocket.close(code=1013, reason="Live stream unavailable")
        return

    raw_symbols = websocket.query_params.get("symbols", "")
    if len(raw_symbols) > 512:
        await websocket.close(code=1009, reason="Stream subscription is too large")
        return
    try:
        symbols = hub.normalize_symbols(set(raw_symbols.split(",")))
        subscriber_id, queue = await hub.subscribe(symbols)
    except ValueError as error:
        status = StreamStatus(
            state=StreamState.UNAVAILABLE,
            timestamp=datetime.now(UTC),
            message=str(error),
        )
        await websocket.send_json(status.model_dump(mode="json"))
        await websocket.close(code=1008, reason="Invalid stream subscription")
        return

    try:
        client_event = asyncio.create_task(websocket.receive())
        while True:
            queued = asyncio.create_task(queue.get())
            done, _ = await asyncio.wait(
                {queued, client_event}, return_when=asyncio.FIRST_COMPLETED
            )
            if client_event in done:
                if client_event.result().get("type") == "websocket.disconnect":
                    queued.cancel()
                    with contextlib.suppress(asyncio.CancelledError):
                        await queued
                    break
                client_event = asyncio.create_task(websocket.receive())
            if queued in done:
                await websocket.send_json(queued.result().model_dump(mode="json"))
    except (WebSocketDisconnect, RuntimeError):
        pass
    finally:
        if not client_event.done():
            client_event.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await client_event
        await hub.unsubscribe(subscriber_id)
