"""Typed application settings loaded from backend/.env without hardcoded secrets."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import parse_qs, urlsplit

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
ENV_FILE = BACKEND_DIR / ".env"

_PLACEHOLDER_MARKERS = (
    "<",
    ">",
    "REPLACE_WITH",
    "YOUR_",
    "CHANGEME",
    "EXAMPLE",
)


class ConfigurationError(RuntimeError):
    """Raised when required backend configuration is missing or unsafe.

    Error messages intentionally never include secret values or raw URLs.
    """


def _looks_like_placeholder(value: str) -> bool:
    upper = value.strip().upper()
    return any(marker in upper for marker in _PLACEHOLDER_MARKERS)


class Settings(BaseSettings):
    """Application settings sourced from environment variables and backend/.env."""

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # Application
    APP_ENV: Literal["development", "testing", "staging", "production"] = "development"
    APP_DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"

    # Database (Supabase PostgreSQL Session Pooler, port 5432, TLS required)
    DATABASE_URL: SecretStr | None = None
    DB_POOL_SIZE: int = Field(default=5, ge=1, le=20)
    DB_MAX_OVERFLOW: int = Field(default=5, ge=0, le=20)
    DB_POOL_RECYCLE_SECONDS: int = Field(default=1800, ge=60, le=7200)

    # JWT authentication
    JWT_SECRET_KEY: SecretStr | None = None
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = Field(default=60, ge=5, le=1440)

    # CORS
    ALLOWED_ORIGINS: str = "http://localhost:5173"

    # Local file storage
    STORAGE_ROOT: str = "../storage"
    MAX_UPLOAD_SIZE_MB: int = Field(default=50, ge=1, le=200)

    # Optional CLI seed settings (never hardcoded)
    INITIAL_ADMIN_NAME: str | None = None
    INITIAL_ADMIN_EMAIL: str | None = None
    INITIAL_ADMIN_PASSWORD: SecretStr | None = None

    @property
    def allowed_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.ALLOWED_ORIGINS.split(",") if origin.strip()]

    def require_database_url(self) -> str:
        """Return a validated PostgreSQL Session Pooler URL without logging secrets."""
        if self.DATABASE_URL is None:
            raise ConfigurationError(
                "DATABASE_URL is missing. Set it in backend/.env or environment variables."
            )

        raw_url = self.DATABASE_URL.get_secret_value().strip()
        if not raw_url:
            raise ConfigurationError("DATABASE_URL is empty.")
        if _looks_like_placeholder(raw_url):
            raise ConfigurationError(
                "DATABASE_URL contains a placeholder value. Provide a real URL locally."
            )

        parsed = urlsplit(raw_url)
        if parsed.scheme != "postgresql+psycopg":
            raise ConfigurationError(
                "DATABASE_URL must use the 'postgresql+psycopg://' SQLAlchemy driver scheme."
            )
        if not parsed.hostname:
            raise ConfigurationError("DATABASE_URL is missing a database host.")
        if parsed.port == 6543:
            raise ConfigurationError(
                "Transaction Pooler port 6543 is not allowed. "
                "Use Supabase Session Pooler port 5432 instead."
            )

        ssl_values = [v.lower() for v in parse_qs(parsed.query).get("sslmode", [])]
        is_local_host = parsed.hostname in {"localhost", "127.0.0.1", "::1"}
        if not is_local_host and not any(
            mode in {"require", "verify-ca", "verify-full"} for mode in ssl_values
        ):
            raise ConfigurationError(
                "Non-local DATABASE_URL must enforce TLS "
                "(include sslmode=require, verify-ca, or verify-full)."
            )

        return raw_url

    def require_jwt_secret_key(self) -> str:
        """Return a validated JWT signing secret without revealing its value."""
        if self.JWT_SECRET_KEY is None:
            raise ConfigurationError(
                "JWT_SECRET_KEY is missing. Set it in backend/.env or environment variables."
            )

        secret = self.JWT_SECRET_KEY.get_secret_value().strip()
        if not secret:
            raise ConfigurationError("JWT_SECRET_KEY is empty.")
        if _looks_like_placeholder(secret):
            raise ConfigurationError(
                "JWT_SECRET_KEY contains a placeholder value. Generate a strong random secret."
            )
        if len(secret) < 32:
            raise ConfigurationError(
                "JWT_SECRET_KEY must be at least 32 characters long."
            )
        return secret

    def validate_startup_settings(self) -> None:
        """Validate required runtime configuration at application startup."""
        self.require_database_url()
        self.require_jwt_secret_key()

        if self.APP_ENV in {"staging", "production"} and self.APP_DEBUG:
            raise ConfigurationError(
                "APP_DEBUG must be false when APP_ENV is staging or production."
            )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings loaded from backend/.env."""
    return Settings()
