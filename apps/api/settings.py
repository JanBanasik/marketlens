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
        if normalized not in {"mock", "alpha_vantage"}:
            raise ValueError("Provider must be mock or alpha_vantage")
        return normalized


@lru_cache
def get_settings() -> Settings:
    return Settings()
