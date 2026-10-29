"""Factory for creating job repositories based on environment configuration."""

import logging

from app.repositories.base import JobRepository
from app.repositories.in_memory import InMemoryJobRepository

logger = logging.getLogger(__name__)


def create_job_repository(
    database_url: str | None = None,
    max_history: int = 50,
    max_events: int = 100,
) -> JobRepository:
    """Create and return the configured JobRepository.

    If database_url is provided and non-empty (PostgreSQL or SQLite), returns a
    SQLJobRepository. Otherwise, falls back cleanly to InMemoryJobRepository.
    """
    if database_url and database_url.strip():
        from app.repositories.sql import SQLJobRepository

        clean_url = database_url.strip()
        # Redact credentials for logging
        display_url = clean_url.split("@")[-1] if "@" in clean_url else clean_url[:15]
        logger.info("Initializing SQLJobRepository with target: ...@%s", display_url)
        return SQLJobRepository(database_url=clean_url, max_events=max_events)

    logger.info("Initializing InMemoryJobRepository for local development/testing.")
    return InMemoryJobRepository(max_history=max_history, max_events=max_events)

