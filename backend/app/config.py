"""Application configuration loaded from environment variables.

Uses pydantic-settings so values can come from the process environment or a local
``.env`` file. No secrets have defaults that would be unsafe to commit.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Core services. Defaults point at a local docker-compose stack; override via env.
    database_url: str = (
        "postgresql+psycopg://rlarena:rlarena_dev_password_change_me@localhost:5432/rlarena"
    )
    redis_url: str = "redis://localhost:6379/0"

    # Comma-separated origins string in env -> list[str] at runtime.
    backend_cors_origins: list[str] = ["http://localhost:5173"]

    # Where checkpoints/replays are written on disk (gitignored).
    artifact_dir: str = "./artifacts"

    # "development" | "production"
    env: str = "development"

    @field_validator("backend_cors_origins", mode="before")
    @classmethod
    def _split_origins(cls, value: object) -> object:
        """Accept either a JSON list or a comma-separated string."""
        if isinstance(value, str) and not value.startswith("["):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @property
    def is_production(self) -> bool:
        return self.env.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
