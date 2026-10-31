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
    execution_backend: str = Field(
        default="none",
        validation_alias=AliasChoices("EXECUTION_BACKEND"),
        description="Active code execution backend ('none', 'local', or 'judge0').",
    )

    # Remote Sandbox (Judge0) Configuration
    judge0_api_url: str | None = Field(
        default=None,
        validation_alias=AliasChoices("JUDGE0_API_URL", "JUDGE0_URL"),
        description="Base URL for Judge0-compatible execution API (e.g. https://judge0-ce.p.rapidapi.com or self-hosted).",
    )
    judge0_api_key: SecretStr | None = Field(
        default=None,
        validation_alias=AliasChoices("JUDGE0_API_KEY", "RAPIDAPI_KEY", "RAPID_API_KEY"),
        description="Optional API key for Judge0 provider (e.g. RapidAPI key or self-hosted X-Auth-Token).",
    )
    judge0_api_host: str | None = Field(
        default=None,
        validation_alias=AliasChoices("JUDGE0_API_HOST", "RAPIDAPI_HOST"),
        description="Optional API host header override (primarily for RapidAPI).",
    )
    judge0_cpp_language_id: int = Field(
        default=54,
        validation_alias=AliasChoices("JUDGE0_CPP_LANGUAGE_ID", "JUDGE0_LANGUAGE_ID"),
        description="Judge0 language ID for C++17 (default: 54 for GCC 9.2.0, or 105 for GCC 14).",
    )
    judge0_cpu_time_limit: float = Field(
        default=2.0,
        ge=0.5,
        le=15.0,
        validation_alias=AliasChoices("JUDGE0_CPU_TIME_LIMIT"),
        description="CPU time limit in seconds per test execution in sandbox.",
    )
    judge0_wall_time_limit: float = Field(
        default=5.0,
        ge=1.0,
        le=30.0,
        validation_alias=AliasChoices("JUDGE0_WALL_TIME_LIMIT"),
        description="Wall-clock time limit in seconds per test execution in sandbox.",
    )
    judge0_memory_limit_kb: int = Field(
        default=256000,
        ge=16000,
        le=1048576,
        validation_alias=AliasChoices("JUDGE0_MEMORY_LIMIT_KB"),
        description="Memory limit in KB per test execution in sandbox (default 256MB).",
    )
    judge0_max_output_bytes: int = Field(
        default=262144,
        ge=1024,
        le=2097152,
        validation_alias=AliasChoices("JUDGE0_MAX_OUTPUT_BYTES"),
        description="Maximum allowed stdout bytes before truncation (default 256KB).",
    )
    judge0_submission_timeout: float = Field(
        default=30.0,
        ge=5.0,
        le=120.0,
        validation_alias=AliasChoices("JUDGE0_SUBMISSION_TIMEOUT"),
        description="Overall timeout in seconds for polling Judge0 submission tokens.",
    )
    judge0_max_concurrent_submissions: int = Field(
        default=4,
        ge=1,
        le=10,
        validation_alias=AliasChoices("JUDGE0_MAX_CONCURRENT_SUBMISSIONS"),
        description="Maximum concurrent HTTP submission requests to Judge0 API.",
    )
    judge0_poll_interval: float = Field(
        default=0.5,
        ge=0.1,
        le=2.0,
        description="Polling interval in seconds when checking submission tokens.",
    )
    judge0_max_retries: int = Field(
        default=2,
        ge=0,
        le=5,
        description="Maximum retries on transient Judge0 network or rate limit (429) errors.",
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

    def get_judge0_api_key(self) -> str | None:
        """Return the raw Judge0 API key if configured."""
        if not self.judge0_api_key:
            return None
        val = self.judge0_api_key.get_secret_value().strip()
        return val if val else None

    @property
    def is_judge0_configured(self) -> bool:
        """Check if Judge0 remote execution backend is active and has a configured URL."""
        if self.execution_backend.lower() == "judge0":
            return bool(self.judge0_api_url and self.judge0_api_url.strip())
        return False

    @property
    def is_local_execution_enabled(self) -> bool:
        """Check if local subprocess compilation and execution is enabled."""
        if self.execution_backend.lower() == "local":
            return True
        # Backward compatibility: ENABLE_CODE_EXECUTION=true defaults to local when EXECUTION_BACKEND is unset/none
        if self.execution_backend.lower() in ("", "none") and self.enable_code_execution:
            return True
        return False

    @property
    def is_execution_enabled(self) -> bool:
        """Return True if either remote sandbox (Judge0) or trusted local execution is active."""
        return self.is_judge0_configured or self.is_local_execution_enabled

    @property
    def effective_execution_backend(self) -> Literal["judge0", "local", "none"]:
        """Determine the active execution backend ('judge0', 'local', or 'none')."""
        if self.is_judge0_configured:
            return "judge0"
        if self.is_local_execution_enabled:
            return "local"
        return "none"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached singleton instance of Settings."""
    return Settings()
