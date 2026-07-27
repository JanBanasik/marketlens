import os
from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_prefix="MARKETLENS_", extra="ignore", case_sensitive=False
    )

    environment: str = "development"
    provider: str = "mock"
    alpha_vantage_api_key: str | None = Field(default=None, repr=False)
    tiingo_api_key: str | None = Field(default=None, repr=False)
    alpaca_api_key: str | None = Field(default=None, repr=False)
    alpaca_api_secret: str | None = Field(default=None, repr=False)
    alpaca_stream_max_symbols: int = Field(default=30, ge=1, le=30)
    alpaca_stream_max_clients: int = Field(default=100, ge=1, le=1000)
    primary_news_enabled: bool = True
    primary_news_cache_ttl_seconds: float = Field(default=300, ge=30)
    event_cache_ttl_seconds: float = Field(default=300, ge=30)
    sec_user_agent: str | None = Field(default=None, repr=False)
    tiingo_history_years: int = Field(default=10, ge=3, le=50)
    tiingo_min_quote_cache_ttl_seconds: float = Field(default=600, ge=0)
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    quote_cache_ttl_seconds: float = Field(default=20, ge=0)
    history_cache_ttl_seconds: float = Field(default=21600, ge=0)
    analytics_cache_ttl_seconds: float = Field(default=300, ge=0)
    cache_directory: Path = Path("data/cache")
    log_level: str = "INFO"

    @field_validator("provider")
    @classmethod
    def validate_provider(cls, value: str) -> str:
        normalized = value.lower()
        if normalized not in {"mock", "alpha_vantage", "tiingo", "composite"}:
            raise ValueError("Provider must be mock, alpha_vantage, tiingo, or composite")
        return normalized

    @property
    def allowed_origins(self) -> list[str]:
        origins = [origin.rstrip("/") for origin in self.cors_origins]
        for variable in ("VERCEL_URL", "VERCEL_BRANCH_URL", "VERCEL_PROJECT_PRODUCTION_URL"):
            hostname = os.getenv(variable, "").strip().rstrip("/")
            if not hostname:
                continue
            origin = hostname if "://" in hostname else f"https://{hostname}"
            origins.append(origin)
        return list(dict.fromkeys(origins))


@lru_cache
def get_settings() -> Settings:
    return Settings()
