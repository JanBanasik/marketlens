import asyncio
from datetime import UTC, datetime
from typing import Any

import pytest
from marketlens.streaming import AlpacaQuoteStreamHub, QuoteTick, StreamMessage

from apps.api.routes.stream import quote_stream


class FakeStreamHub:
    def __init__(self) -> None:
        self.unsubscribed: list[int] = []

    normalize_symbols = staticmethod(AlpacaQuoteStreamHub.normalize_symbols)

    async def subscribe(self, symbols: set[str]) -> tuple[int, asyncio.Queue[StreamMessage]]:
        queue: asyncio.Queue[StreamMessage] = asyncio.Queue()
        await queue.put(
            QuoteTick(
                symbol=next(iter(symbols)),
                price=101.25,
                timestamp=datetime(2026, 7, 27, 17, 0, tzinfo=UTC),
                event_kind="trade",
            )
        )
        return 7, queue

    async def unsubscribe(self, subscriber_id: int) -> None:
        self.unsubscribed.append(subscriber_id)


class FakeWebSocket:
    def __init__(self, symbols: str) -> None:
        self.headers: dict[str, str] = {}
        self.query_params = {"symbols": symbols}
        self.accepted = False
        self.sent: list[dict[str, Any]] = []
        self.closed: tuple[int, str] | None = None
        self._message_sent = asyncio.Event()

    async def accept(self) -> None:
        self.accepted = True

    async def send_json(self, message: dict[str, Any]) -> None:
        self.sent.append(message)
        self._message_sent.set()

    async def close(self, code: int, reason: str) -> None:
        self.closed = (code, reason)

    async def receive(self) -> dict[str, str]:
        await self._message_sent.wait()
        return {"type": "websocket.disconnect"}


@pytest.mark.asyncio
async def test_websocket_gateway_emits_normalized_ticks_and_cleans_up_subscription() -> None:
    hub = FakeStreamHub()
    websocket = FakeWebSocket("AAPL")

    await quote_stream(websocket, hub)  # type: ignore[arg-type]

    assert websocket.accepted is True
    assert websocket.sent == [
        {
            "type": "quote_tick",
            "source_id": "alpaca",
            "source_url": "https://alpaca.markets/data",
            "symbol": "AAPL",
            "price": 101.25,
            "bid_price": None,
            "ask_price": None,
            "timestamp": "2026-07-27T17:00:00Z",
            "event_kind": "trade",
            "provider": "Alpaca IEX",
            "data_kind": "real_time",
        }
    ]
    assert hub.unsubscribed == [7]


@pytest.mark.asyncio
async def test_websocket_gateway_rejects_invalid_symbols_without_upstream_subscription() -> None:
    hub = FakeStreamHub()
    websocket = FakeWebSocket("AAPL/..")

    await quote_stream(websocket, hub)  # type: ignore[arg-type]

    assert websocket.accepted is True
    assert websocket.sent[0]["type"] == "stream_status"
    assert websocket.sent[0]["state"] == "unavailable"
    assert "valid market symbol" in websocket.sent[0]["message"]
    assert websocket.closed == (1008, "Invalid stream subscription")
    assert hub.unsubscribed == []


@pytest.mark.asyncio
async def test_websocket_gateway_rejects_oversized_subscriptions() -> None:
    hub = FakeStreamHub()
    websocket = FakeWebSocket("A" * 513)

    await quote_stream(websocket, hub)  # type: ignore[arg-type]

    assert websocket.accepted is True
    assert websocket.sent == []
    assert websocket.closed == (1009, "Stream subscription is too large")
    assert hub.unsubscribed == []
