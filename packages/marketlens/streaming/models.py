from datetime import datetime
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from marketlens.data.models import DataKind


class StreamState(StrEnum):
    IDLE = "idle"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    RECONNECTING = "reconnecting"
    UNAVAILABLE = "unavailable"


class QuoteTick(BaseModel):
    model_config = ConfigDict(frozen=True)

    type: Literal["quote_tick"] = "quote_tick"
    source_id: Literal["alpaca"] = "alpaca"
    source_url: Literal["https://alpaca.markets/data"] = "https://alpaca.markets/data"
    symbol: str
    price: float = Field(gt=0)
    bid_price: float | None = Field(default=None, gt=0)
    ask_price: float | None = Field(default=None, gt=0)
    timestamp: datetime
    event_kind: Literal["trade", "quote"]
    provider: str = "Alpaca IEX"
    data_kind: DataKind = DataKind.REAL_TIME


class StreamStatus(BaseModel):
    model_config = ConfigDict(frozen=True)

    type: Literal["stream_status"] = "stream_status"
    state: StreamState
    timestamp: datetime
    symbols: list[str] = Field(default_factory=list)
    message: str | None = None
    retry_in_seconds: float | None = Field(default=None, ge=0)


StreamMessage = QuoteTick | StreamStatus
