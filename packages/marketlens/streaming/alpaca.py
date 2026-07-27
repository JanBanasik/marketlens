from __future__ import annotations

import asyncio
import contextlib
import json
import re
from datetime import UTC, datetime
from typing import Any

import structlog
from websockets.asyncio.client import ClientConnection, connect

from marketlens.streaming.models import QuoteTick, StreamMessage, StreamState, StreamStatus

logger = structlog.get_logger(__name__)
_SAFE_SYMBOL = re.compile(r"^[A-Z0-9.^=_-]{1,15}$")


class AlpacaQuoteStreamHub:
    """One authenticated Alpaca connection fanned out to browser-safe subscriber queues."""

    url = "wss://stream.data.alpaca.markets/v2/iex"

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        *,
        max_symbols: int = 30,
        max_subscribers: int = 100,
        queue_size: int = 200,
    ) -> None:
        if not api_key or not api_secret:
            raise ValueError("Alpaca stream credentials are required")
        if max_symbols < 1:
            raise ValueError("Alpaca stream symbol limit must be positive")
        if max_subscribers < 1 or queue_size < 1:
            raise ValueError("Alpaca stream subscriber and queue limits must be positive")
        self._api_key = api_key
        self._api_secret = api_secret
        self.max_symbols = max_symbols
        self.max_subscribers = max_subscribers
        self.queue_size = queue_size
        self._subscribers: dict[int, tuple[set[str], asyncio.Queue[StreamMessage]]] = {}
        self._next_subscriber_id = 1
        self._changed = asyncio.Event()
        self._stopping = asyncio.Event()
        self._task: asyncio.Task[None] | None = None
        self._state = StreamState.IDLE

    @property
    def state(self) -> StreamState:
        return self._state

    @property
    def desired_symbols(self) -> set[str]:
        return set().union(*(symbols for symbols, _ in self._subscribers.values()))

    async def start(self) -> None:
        if self._task is not None and not self._task.done():
            return
        self._stopping.clear()
        self._task = asyncio.create_task(self._run(), name="alpaca-quote-stream")

    async def stop(self) -> None:
        self._stopping.set()
        self._changed.set()
        if self._task is not None:
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._task
            self._task = None
        self._state = StreamState.IDLE

    @staticmethod
    def normalize_symbols(symbols: set[str]) -> set[str]:
        normalized = {value.strip().upper() for value in symbols if value.strip()}
        if not normalized or any(not _SAFE_SYMBOL.fullmatch(value) for value in normalized):
            raise ValueError("At least one valid market symbol is required")
        return normalized

    async def subscribe(self, symbols: set[str]) -> tuple[int, asyncio.Queue[StreamMessage]]:
        normalized = self.normalize_symbols(symbols)
        if len(self._subscribers) >= self.max_subscribers:
            raise ValueError("The live stream has reached its client capacity")
        combined = self.desired_symbols | normalized
        if len(combined) > self.max_symbols:
            raise ValueError(
                f"The free Alpaca stream supports at most {self.max_symbols} unique symbols"
            )
        subscriber_id = self._next_subscriber_id
        self._next_subscriber_id += 1
        queue: asyncio.Queue[StreamMessage] = asyncio.Queue(maxsize=self.queue_size)
        self._subscribers[subscriber_id] = (normalized, queue)
        self._put(
            queue,
            self._status(
                self._state,
                symbols=sorted(normalized),
                message="Waiting for the upstream stream"
                if self._state is StreamState.IDLE
                else None,
            ),
        )
        self._changed.set()
        return subscriber_id, queue

    async def unsubscribe(self, subscriber_id: int) -> None:
        self._subscribers.pop(subscriber_id, None)
        self._changed.set()

    def _status(
        self,
        state: StreamState,
        *,
        symbols: list[str] | None = None,
        message: str | None = None,
        retry_in_seconds: float | None = None,
    ) -> StreamStatus:
        return StreamStatus(
            state=state,
            timestamp=datetime.now(UTC),
            symbols=symbols if symbols is not None else sorted(self.desired_symbols),
            message=message,
            retry_in_seconds=retry_in_seconds,
        )

    @staticmethod
    def _put(queue: asyncio.Queue[StreamMessage], message: StreamMessage) -> None:
        if queue.full():
            with contextlib.suppress(asyncio.QueueEmpty):
                queue.get_nowait()
        queue.put_nowait(message)

    async def _broadcast(self, message: StreamMessage) -> None:
        for symbols, queue in self._subscribers.values():
            if isinstance(message, QuoteTick) and message.symbol not in symbols:
                continue
            self._put(queue, message)

    async def _set_state(
        self,
        state: StreamState,
        *,
        message: str | None = None,
        retry_in_seconds: float | None = None,
    ) -> None:
        self._state = state
        await self._broadcast(
            self._status(state, message=message, retry_in_seconds=retry_in_seconds)
        )

    async def _wait_for_symbols(self) -> set[str]:
        while not self._stopping.is_set():
            symbols = self.desired_symbols
            if symbols:
                return symbols
            self._changed.clear()
            await self._set_state(StreamState.IDLE)
            await self._changed.wait()
        return set()

    async def _run(self) -> None:
        attempt = 0
        while not self._stopping.is_set():
            symbols = await self._wait_for_symbols()
            if not symbols or self._stopping.is_set():
                continue
            try:
                await self._set_state(StreamState.CONNECTING)
                await self._stream()
                attempt = 0
            except asyncio.CancelledError:
                raise
            except PermissionError as error:
                logger.warning("alpaca_stream_rejected", error_type=type(error).__name__)
                await self._set_state(
                    StreamState.UNAVAILABLE,
                    message="Live IEX authentication or subscription was rejected",
                )
                await self._stopping.wait()
            except Exception as error:
                attempt += 1
                retry = min(30.0, float(2 ** min(attempt, 5)))
                logger.warning(
                    "alpaca_stream_disconnected", error_type=type(error).__name__, retry=retry
                )
                await self._set_state(
                    StreamState.RECONNECTING,
                    message="Live IEX stream interrupted; REST quotes remain available",
                    retry_in_seconds=retry,
                )
                try:
                    await asyncio.wait_for(self._changed.wait(), timeout=retry)
                    self._changed.clear()
                except TimeoutError:
                    pass

    async def _stream(self) -> None:
        async with connect(
            self.url,
            open_timeout=10,
            ping_interval=20,
            ping_timeout=20,
            close_timeout=5,
            max_size=1_000_000,
        ) as websocket:
            await self._authenticate(websocket)
            subscribed: set[str] = set()
            subscribed = await self._sync_subscriptions(websocket, subscribed)
            await self._set_state(StreamState.CONNECTED)
            while not self._stopping.is_set() and self.desired_symbols:
                receive = asyncio.create_task(websocket.recv())
                changed = asyncio.create_task(self._changed.wait())
                tasks = {receive, changed}
                try:
                    done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
                finally:
                    for task in tasks:
                        if not task.done():
                            task.cancel()
                    await asyncio.gather(*tasks, return_exceptions=True)
                if changed in done:
                    self._changed.clear()
                    subscribed = await self._sync_subscriptions(websocket, subscribed)
                if receive in done:
                    raw = receive.result()
                    await self.handle_upstream_payload(raw)
            if subscribed:
                await websocket.send(
                    json.dumps(
                        {
                            "action": "unsubscribe",
                            "trades": sorted(subscribed),
                            "quotes": sorted(subscribed),
                        }
                    )
                )

    async def _authenticate(self, websocket: ClientConnection) -> None:
        welcome = self._decode(await websocket.recv())
        if not self._success(welcome, "connected"):
            raise ConnectionError("Alpaca stream did not acknowledge the connection")
        await websocket.send(
            json.dumps({"action": "auth", "key": self._api_key, "secret": self._api_secret})
        )
        authenticated = self._decode(await websocket.recv())
        if not self._success(authenticated, "authenticated"):
            raise PermissionError("Alpaca stream authentication failed")

    async def _sync_subscriptions(
        self, websocket: ClientConnection, subscribed: set[str]
    ) -> set[str]:
        desired = self.desired_symbols
        additions = desired - subscribed
        removals = subscribed - desired
        if additions:
            await websocket.send(
                json.dumps(
                    {
                        "action": "subscribe",
                        "trades": sorted(additions),
                        "quotes": sorted(additions),
                    }
                )
            )
        if removals:
            await websocket.send(
                json.dumps(
                    {
                        "action": "unsubscribe",
                        "trades": sorted(removals),
                        "quotes": sorted(removals),
                    }
                )
            )
        return desired

    @staticmethod
    def _decode(payload: str | bytes) -> list[dict[str, Any]]:
        if isinstance(payload, bytes):
            payload = payload.decode("utf-8")
        decoded: object = json.loads(payload)
        if not isinstance(decoded, list):
            raise ValueError("Alpaca stream payload was not a list")
        return [item for item in decoded if isinstance(item, dict)]

    @staticmethod
    def _success(messages: list[dict[str, Any]], expected: str) -> bool:
        return any(item.get("T") == "success" and item.get("msg") == expected for item in messages)

    async def handle_upstream_payload(self, payload: str | bytes) -> None:
        for item in self._decode(payload):
            event_type = item.get("T")
            symbol = str(item.get("S") or "").upper()
            timestamp_value = item.get("t")
            if not _SAFE_SYMBOL.fullmatch(symbol) or not timestamp_value:
                continue
            try:
                timestamp = datetime.fromisoformat(
                    str(timestamp_value).replace("Z", "+00:00")
                ).astimezone(UTC)
            except ValueError:
                continue
            if event_type == "t" and item.get("p") is not None:
                try:
                    price = float(item["p"])
                except (TypeError, ValueError):
                    continue
                if price <= 0:
                    continue
                await self._broadcast(
                    QuoteTick(
                        symbol=symbol,
                        price=price,
                        timestamp=timestamp,
                        event_kind="trade",
                    )
                )
            elif event_type == "q":
                try:
                    bid = float(item["bp"]) if item.get("bp") is not None else None
                    ask = float(item["ap"]) if item.get("ap") is not None else None
                except (TypeError, ValueError):
                    continue
                quote_price = (bid + ask) / 2 if bid is not None and ask is not None else bid or ask
                if quote_price is None or quote_price <= 0:
                    continue
                await self._broadcast(
                    QuoteTick(
                        symbol=symbol,
                        price=quote_price,
                        bid_price=bid,
                        ask_price=ask,
                        timestamp=timestamp,
                        event_kind="quote",
                    )
                )
