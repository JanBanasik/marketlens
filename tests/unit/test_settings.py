import pytest

from apps.api.settings import Settings


def test_allowed_origins_include_vercel_deployment_urls(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("VERCEL_URL", "marketlens-preview.vercel.app")
    monkeypatch.setenv("VERCEL_PROJECT_PRODUCTION_URL", "https://marketlens.vercel.app/")

    settings = Settings(_env_file=None, cors_origins=["http://localhost:5173/"])

    assert settings.allowed_origins == [
        "http://localhost:5173",
        "https://marketlens-preview.vercel.app",
        "https://marketlens.vercel.app",
    ]
