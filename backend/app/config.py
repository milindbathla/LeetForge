"""Centralized application configuration using Pydantic Settings."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import AliasChoices, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

# Determine potential root directory for locating .env
_CURRENT_DIR = Path(__file__).resolve().parent
_BACKEND_DIR = _CURRENT_DIR.parent
_REPO_ROOT = _BACKEND_DIR.parent


class Settings(BaseSettings):
    """Application settings with environment variable loading and validation."""

    model_config = SettingsConfigDict(
        env_file=(
            str(_CURRENT_DIR / ".env"),
            str(_BACKEND_DIR / ".env"),
            str(_REPO_ROOT / ".env"),
            ".env",
        ),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Google Gemini Configuration
    gemini_api_key: SecretStr | None = Field(
        default=None,
        validation_alias=AliasChoices("GEMINI_API_KEY", "GOOGLE_API_KEY"),
        description="Google Gemini API key. Secret value never printed directly.",
    )
    gemini_model: str = Field(
        default="gemini-2.5-flash",
        validation_alias=AliasChoices("GEMINI_MODEL"),
        description="Gemini model identifier for LangChain invocations.",
    )

    # Application Environment
    app_env: str = Field(
        default="development",
        validation_alias=AliasChoices("APP_ENV"),
        description="Deployment environment (development, test, production).",
    )

    # Logging Level
    log_level: str = Field(
        default="INFO",
        validation_alias=AliasChoices("LOG_LEVEL"),
        description="Standard logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL).",
    )

    # Database Persistence Configuration
    database_url: SecretStr | None = Field(
        default=None,
        validation_alias=AliasChoices("DATABASE_URL", "POSTGRES_URL"),
        description="PostgreSQL or SQLite database connection string for job persistence.",
    )

    # CORS Frontend Origins
    frontend_origins: str = Field(
        default="",
        validation_alias=AliasChoices("FRONTEND_ORIGINS", "CORS_ORIGINS"),
        description="Comma-separated allowed CORS origins for frontend client.",
    )

    # Security & Execution Configuration
    enable_code_execution: bool = Field(
        default=False,
        validation_alias=AliasChoices("ENABLE_CODE_EXECUTION", "ALLOW_CODE_EXECUTION"),
        description=(
            "Explicit security flag required to enable local C++ compilation and execution. "
            "Disabled by default for security. Public deployment is prohibited without containerized sandboxing."
        ),
    )

    # Concurrency & Resource Bounds
    max_concurrent_jobs: int = Field(
        default=2,
        validation_alias=AliasChoices("MAX_CONCURRENT_JOBS"),
        ge=1,
        le=10,
        description="Maximum number of solve workflows running concurrently.",
    )
    max_repair_budget: int = Field(
        default=3,
        validation_alias=AliasChoices("MAX_REPAIR_BUDGET", "MAX_REPAIRS"),
        ge=0,
        le=3,
        description="Maximum repair attempts allowed globally by the backend.",
    )
    max_event_history_per_job: int = Field(
        default=100,
        ge=10,
        le=1000,
        description="Maximum number of stage events retained per job to bound memory.",
    )
    max_jobs_history: int = Field(
        default=50,
        ge=5,
        le=500,
        description="Maximum number of completed/failed jobs retained in memory.",
    )

    def require_gemini_api_key(self) -> str:
        """Return the raw Gemini API key if present, or raise a clean descriptive ValueError.

        Ensures that missing credentials yield actionable errors without leaking secrets.
        """
        if not self.gemini_api_key or not self.gemini_api_key.get_secret_value().strip():
            raise ValueError(
                "GEMINI_API_KEY is not configured. Please set GEMINI_API_KEY in your environment or .env file."
            )
        return self.gemini_api_key.get_secret_value()

    def get_database_url(self) -> str | None:
        """Return the raw database connection URL if configured."""
        if not self.database_url:
            return None
        val = self.database_url.get_secret_value().strip()
        return val if val else None


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached singleton instance of Settings."""
    return Settings()
