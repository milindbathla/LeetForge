"""Thread-safe in-memory job repository for development and automated tests."""

import threading

from app.api.schemas import StageEvent
from app.models.job import JobRecord, _utc_now_iso
from app.repositories.base import JobRepository


class InMemoryJobRepository(JobRepository):
    """In-memory implementation of JobRepository."""

    def __init__(self, max_history: int = 50, max_events: int = 100, max_jobs: int | None = None) -> None:
        self.max_history = max_jobs if max_jobs is not None else max_history
        self.max_events = max_events
        self._jobs: dict[str, JobRecord] = {}
        self._events: dict[str, list[StageEvent]] = {}
        self._lock = threading.RLock()

    def create_job(self, record: JobRecord) -> None:
        with self._lock:
            if len(self._jobs) >= self.max_history:
                self._prune_old_terminal_jobs()
            self._jobs[record.job_id] = record
            self._events[record.job_id] = list(record.events)

    def _prune_old_terminal_jobs(self) -> None:
        terminal_ids = [
            jid
            for jid, rec in self._jobs.items()
            if rec.status in ("completed", "failed", "unsupported", "inconclusive")
        ]
        terminal_ids.sort(key=lambda jid: self._jobs[jid].created_at)
        prune_count = max(1, len(self._jobs) - self.max_history + 1)
        for jid in terminal_ids[:prune_count]:
            self._jobs.pop(jid, None)
            self._events.pop(jid, None)

    def get_job(self, job_id: str) -> JobRecord | None:
        with self._lock:
            record = self._jobs.get(job_id)
            if record:
                record.events = list(self._events.get(job_id, []))
            return record

    def update_job(self, record: JobRecord) -> None:
        with self._lock:
            self._jobs[record.job_id] = record

    def list_jobs(self, limit: int = 50) -> list[JobRecord]:
        with self._lock:
            sorted_jobs = sorted(
                self._jobs.values(),
                key=lambda j: j.created_at,
                reverse=True,
            )
            return sorted_jobs[:limit]

    def append_event(self, job_id: str, event: StageEvent) -> None:
        with self._lock:
            if job_id not in self._events:
                self._events[job_id] = []
            ev_list = self._events[job_id]
            if len(ev_list) >= self.max_events:
                keep_recent = max(0, self.max_events - 2)
                ev_list = [ev_list[0]] + (ev_list[-keep_recent:] if keep_recent > 0 else [])
            ev_list.append(event)
            self._events[job_id] = ev_list

            record = self._jobs.get(job_id)
            if record:
                record.events = list(ev_list)
                record.update_timestamp()

    def get_events(self, job_id: str, offset: int = 0) -> list[StageEvent]:
        with self._lock:
            evs = self._events.get(job_id, [])
            return list(evs[offset:])

    def count_active_jobs(self) -> int:
        with self._lock:
            return sum(
                1 for j in self._jobs.values() if j.status in ("pending", "running")
            )

    def recover_interrupted_jobs(self) -> int:
        with self._lock:
            count = 0
            now = _utc_now_iso()
            for record in self._jobs.values():
                if record.status in ("pending", "running"):
                    record.status = "failed"
                    record.error = "Job execution was interrupted due to server shutdown or restart."
                    record.error_category = "SERVER_RESTARTED_INTERRUPTED"
                    record.failed_stage = record.current_stage or "unknown"
                    record.updated_at = now
                    fail_event = StageEvent(
                        job_id=record.job_id,
                        stage=record.failed_stage,
                        event="job_failed",
                        message="Job execution was interrupted by server restart.",
                        timestamp=now,
                        data={
                            "error": record.error,
                            "error_category": record.error_category,
                            "failed_stage": record.failed_stage,
                        },
                    )
                    self.append_event(record.job_id, fail_event)
                    count += 1
            return count
