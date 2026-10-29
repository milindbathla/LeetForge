"""Job persistence repository abstractions and implementations."""

from app.repositories.base import JobRepository
from app.repositories.factory import create_job_repository
from app.repositories.in_memory import InMemoryJobRepository
from app.repositories.sql import SQLJobRepository

__all__ = [
    "JobRepository",
    "InMemoryJobRepository",
    "SQLJobRepository",
    "create_job_repository",
]

