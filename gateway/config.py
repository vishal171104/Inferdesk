"""Application configuration.

All config comes from the environment (or a local .env file) — never from
hardcoded values. If a value is present but invalid, the app must refuse to
start with a clear error instead of booting in a broken state.
"""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="INFERDESK_",
        env_file=".env",
        env_file_encoding="utf-8",
    )

    app_name: str = "inferdesk"
    # Literal, not str: a typo like "prod" fails at startup, not in production.
    environment: Literal["development", "test", "production"] = "development"
    # No default on purpose: an app that cannot know its database must not boot.
    database_url: str
    # Upload size cap in bytes (default 10 MiB) — bounds memory per request.
    max_upload_bytes: int = 10 * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    """Build settings once and reuse them (env vars don't change mid-process)."""
    return Settings()
