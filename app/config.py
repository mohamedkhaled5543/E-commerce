"""
app/config.py
─────────────────────────────────────────────────────────────────────────────
Centralised application settings loaded from environment variables / .env.
Using pydantic-settings ensures every value is type-validated at startup.

Defaults are for LOCAL DEVELOPMENT ONLY (SQLite + dev secret) so the app
runs out of the box with `uvicorn app.main:app`. Docker Compose and any real
deployment must set DATABASE_URL, SECRET_KEY and FIRST_ADMIN_PASSWORD via
the environment — see .env.example.
─────────────────────────────────────────────────────────────────────────────
Member responsibility: Member 1 (auth branch)
"""

import warnings
from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_DEV_SECRET = "dev-only-secret-change-me-in-production"


class Settings(BaseSettings):
    # ── Application ──────────────────────────────────────────────────────────
    app_name: str = "E-Commerce API"
    app_version: str = "1.0.0"
    debug: bool = False

    # ── Database ─────────────────────────────────────────────────────────────
    # Local dev default: SQLite file. Docker/production: PostgreSQL URL.
    database_url: str = "sqlite:///./ecommerce.db"

    # ── Redis ────────────────────────────────────────────────────────────────
    redis_url: str = "redis://localhost:6379/0"
    cache_expire_seconds: int = 300  # 5-minute default TTL

    # ── JWT ──────────────────────────────────────────────────────────────────
    # DEV DEFAULT ONLY — set SECRET_KEY in the environment for any real use.
    # Generate one with: openssl rand -hex 32
    secret_key: str = _DEV_SECRET
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # ── First Admin (seeded on startup) ──────────────────────────────────────
    first_admin_email: str = "admin@ecommerce.com"
    first_admin_password: str = "Admin@123"  # dev default, override in env
    first_admin_username: str = "admin"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @model_validator(mode="after")
    def _warn_on_dev_defaults(self) -> "Settings":
        if not self.debug and self.secret_key == _DEV_SECRET:
            warnings.warn(
                "SECRET_KEY is using the built-in development default. "
                "Set a long random SECRET_KEY in the environment before "
                "deploying anywhere real.",
                stacklevel=2,
            )
        return self


@lru_cache()
def get_settings() -> Settings:
    """Return a cached Settings instance (the .env file is read once)."""
    return Settings()


# Convenience singleton used throughout the app
settings = get_settings()
