"""Application configuration.

Settings are read from environment variables (prefixed ``COOKING_``) or an
optional ``.env`` file. A single cached :class:`Settings` instance is shared by
the whole application through :func:`get_settings`.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

Environment = Literal["development", "test", "production"]


class Settings(BaseSettings):
    """Strongly-typed application settings."""

    model_config = SettingsConfigDict(
        env_prefix="COOKING_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Cooking Companion"
    environment: Environment = "development"

    database_url: str = "sqlite:///./cooking_companion.db"
    # Emit SQL to the log; handy while developing, noisy otherwise.
    database_echo: bool = False

    secret_key: str = "change-me-in-production"
    # How long an issued session stays valid, in seconds (default 14 days).
    session_max_age: int = 14 * 24 * 60 * 60

    # Root directory of the file store for uploaded media.
    media_root: str = "./media/uploads"
    # Largest upload accepted, in bytes (default 8 MiB).
    max_upload_bytes: int = 8 * 1024 * 1024

    default_page_size: int = Field(default=20, ge=1)
    max_page_size: int = Field(default=100, ge=1)

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def is_testing(self) -> bool:
        return self.environment == "test"


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide settings instance (constructed once)."""

    return Settings()
