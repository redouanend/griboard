"""Application settings, read from the environment and from `.env`."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # `.env` at the repo root (docker compose, local runs from api/) or in api/.
    model_config = SettingsConfigDict(
        env_file=("../.env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Database (postgresql+psycopg://user:pass@host:5432/db)
    database_url: str = ""

    # Provider API keys (empty: only the fake providers can run)
    anthropic_api_key: str = ""
    openrouter_api_key: str = ""
    gemini_api_key: str = ""

    # Provider selection: "fake" until the real adapters land (S08, S11)
    llm_provider: str = "fake"
    tts_provider: str = "fake"
    stt_provider: str = "fake"

    # Call limits, applied to every provider call (see app/providers/limits.py)
    llm_max_concurrency: int = 4
    tts_max_concurrency: int = 4
    stt_max_concurrency: int = 4
    provider_timeout_s: float = 60.0
    provider_max_retries: int = 3
    provider_backoff_base_s: float = 0.5
    provider_backoff_max_s: float = 20.0

    # Acceptance scenarios served on /scenario/recette/{nn} (empty: docs/recette/scenarios of
    # the repo; in docker compose, ./docs/recette is mounted at /docs/recette)
    recette_dir: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()
