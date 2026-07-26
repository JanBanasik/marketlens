from typing import Any

from marketlens.data.models import NewsArticle
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    provider: str
    environment: str


class ErrorDetail(BaseModel):
    code: str
    message: str
    context: dict[str, Any] = Field(default_factory=dict)


class ErrorResponse(BaseModel):
    error: ErrorDetail


class NewsResponse(BaseModel):
    articles: list[NewsArticle]
    available: bool
    message: str | None = None
