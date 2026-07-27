import asyncio
import json
from datetime import UTC, datetime

import pytest
from marketlens.streaming import AlpacaQuoteStreamHub, QuoteTick, StreamState, StreamStatus


@pytest.mark.asyncio
async def test_stream_hub_routes_normalized_quote_and_trade_ticks_by_symbol() -> None:
    hub = AlpacaQuoteStreamHub("test-key", "test-secret", max_symbols=2)
    aapl_id, aapl_queue = await hub.subscribe({"aapl"})
    msft_id, msft_queue = await hub.subscribe({"MSFT"})
    assert isinstance(await aapl_queue.get(), StreamStatus)
    assert isinstance(await msft_queue.get(), StreamStatus)
    assert hub.desired_symbols == {"AAPL", "MSFT"}

    await hub.handle_upstream_payload(
        json.dumps(
            [
                {
                    "T": "q",
                    "S": "AAPL",
                    "bp": 336.48,
                    "ap": 336.52,
                    "t": "2026-07-27T16:58:12.432910433Z",
                },
                {
                    "T": "t",
                    "S": "MSFT",
                    "p": 505.25,
                    "t": "2026-07-27T16:58:13.000000Z",
                },
            ]
        )
    )

    aapl = await asyncio.wait_for(aapl_queue.get(), timeout=0.1)
    msft = await asyncio.wait_for(msft_queue.get(), timeout=0.1)
    assert isinstance(aapl, QuoteTick)
    assert aapl.symbol == "AAPL"
    assert aapl.price == pytest.approx(336.50)
    assert aapl.event_kind == "quote"
    assert aapl.timestamp == datetime(2026, 7, 27, 16, 58, 12, 432910, tzinfo=UTC)
    assert isinstance(msft, QuoteTick)
    assert msft.symbol == "MSFT"
    assert msft.price == pytest.approx(505.25)
    assert msft.event_kind == "trade"

    await hub.unsubscribe(aapl_id)
    await hub.unsubscribe(msft_id)
    assert hub.desired_symbols == set()


@pytest.mark.asyncio
async def test_stream_hub_enforces_global_free_plan_symbol_limit() -> None:
    hub = AlpacaQuoteStreamHub("test-key", "test-secret", max_symbols=2)
    _, first = await hub.subscribe({"AAPL", "SPY"})
    await first.get()
    with pytest.raises(ValueError, match="at most 2 unique symbols"):
        await hub.subscribe({"MSFT"})
    with pytest.raises(ValueError, match="valid market symbol"):
        await hub.subscribe({"AAPL/../../"})


@pytest.mark.asyncio
async def test_stream_hub_enforces_client_capacity() -> None:
    hub = AlpacaQuoteStreamHub("test-key", "test-secret", max_symbols=2, max_subscribers=1)
    await hub.subscribe({"AAPL"})
    with pytest.raises(ValueError, match="client capacity"):
        await hub.subscribe({"AAPL"})


@pytest.mark.asyncio
async def test_stream_hub_ignores_a_malformed_tick_without_dropping_valid_data() -> None:
    hub = AlpacaQuoteStreamHub("test-key", "test-secret")
    _, queue = await hub.subscribe({"AAPL"})
    await queue.get()

    await hub.handle_upstream_payload(
        json.dumps(
            [
                {"T": "q", "S": "AAPL", "bp": "bad", "ap": 101, "t": "not-a-date"},
                {"T": "t", "S": "AAPL", "p": 100.5, "t": "2026-07-27T17:00:00Z"},
            ]
        )
    )

    tick = await asyncio.wait_for(queue.get(), timeout=0.1)
    assert isinstance(tick, QuoteTick)
    assert tick.price == 100.5


@pytest.mark.asyncio
async def test_stream_hub_starts_idle_and_stops_without_opening_upstream() -> None:
    hub = AlpacaQuoteStreamHub("test-key", "test-secret")
    await hub.start()
    await asyncio.sleep(0)
    assert hub.state is StreamState.IDLE
    await hub.stop()
    assert hub.state is StreamState.IDLE
