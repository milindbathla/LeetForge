"""Abstract repository interface for job and event persistence."""

from abc import ABC, abstractmethod

from app.api.schemas import StageEvent
from app.models.job import JobRecord


class JobRepository(ABC):
    """Abstract interface defining required storage operations for jobs and events."""

    @abstractmethod
    def create_job(self, record: JobRecord) -> None:
        """Persist a newly registered job record."""

    @abstractmethod
    def get_job(self, job_id: str) -> JobRecord | None:
        """Retrieve a job record by ID."""

    @abstractmethod
    def update_job(self, record: JobRecord) -> None:
        """Update an existing job record with latest state, stage, and metadata."""

    @abstractmethod
    def list_jobs(self, limit: int = 50) -> list[JobRecord]:
        """List recent jobs ordered by creation timestamp descending."""

    @abstractmethod
    def append_event(self, job_id: str, event: StageEvent) -> None:
        """Persist an execution event for a job."""

    @abstractmethod
    def get_events(self, job_id: str, offset: int = 0) -> list[StageEvent]:
        """Retrieve events for a job starting from offset index."""

    @abstractmethod
    def count_active_jobs(self) -> int:
        """Return the number of currently active ('pending' or 'running') jobs."""

    @abstractmethod
    def recover_interrupted_jobs(self) -> int:
        """Safely transition jobs left in 'pending' or 'running' status across restarts.

        Marks interrupted jobs as failed with clear explanatory reason without
        re-running LLM generation. Returns the number of recovered jobs.
        """

    def close(self) -> None:
        """Close any open connections or connection pools. Default no-op."""
        pass
