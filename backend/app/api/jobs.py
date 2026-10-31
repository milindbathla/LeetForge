"""Job management service for executing and streaming LeetForge LangGraph workflows."""

import asyncio
from collections.abc import AsyncGenerator
import logging
import threading
import time
from typing import Any
import uuid

from app.api.exceptions import ConcurrencyLimitExceededError
from app.api.schemas import SolveJobStatusResponse, StageEvent
from app.graph.nodes import GraphDependencies
from app.graph.state import create_initial_state
from app.graph.workflow import create_leetforge_workflow
from app.models.evaluation import VerificationVerdict
from app.models.job import JobRecord, _utc_now_iso
from app.repositories.base import JobRepository
from app.repositories.in_memory import InMemoryJobRepository

logger = logging.getLogger(__name__)


class JobManager:
    """Centralized job manager coordinating workflow execution, persistence, and SSE broadcasting."""

    def __init__(
        self,
        max_concurrent_jobs: int = 2,
        max_job_history: int = 50,
        max_events_per_job: int = 100,
        repository: JobRepository | None = None,
    ) -> None:
        self.max_concurrent_jobs: int = max_concurrent_jobs
        self.max_job_history: int = max_job_history
        self.max_events_per_job: int = max_events_per_job
        self._repository: JobRepository = (
            repository
            if repository is not None
            else InMemoryJobRepository(
                max_history=max_job_history,
                max_events=max_events_per_job,
            )
        )
        self._jobs: dict[str, JobRecord] = {}
        self._active_job_ids: set[str] = set()
        self._threads: dict[str, threading.Thread] = {}
        self._lock = threading.Lock()

    def initialize(self) -> int:
        """Initialize repository and recover any unfinished jobs from prior server runs."""
        recovered = self._repository.recover_interrupted_jobs()
        if recovered > 0:
            logger.warning(
                "JobManager recovered %d interrupted jobs on startup. Marked as failed.",
                recovered,
            )
        return recovered

    def shutdown(self, timeout: float = 5.0) -> None:
        """Gracefully wait for running worker threads to finish on application shutdown."""
        with self._lock:
            active_threads = list(self._threads.values())

        if active_threads:
            logger.info(
                "Waiting up to %.1fs for %d active solve worker(s) to exit...",
                timeout,
                len(active_threads),
            )
            start_time = time.time()
            for thread in active_threads:
                remaining = max(0.1, timeout - (time.time() - start_time))
                if thread.is_alive():
                    thread.join(timeout=remaining)

        # Mark any still-running jobs as interrupted in repository
        with self._lock:
            still_active = list(self._active_job_ids)
            now = _utc_now_iso()
            for jid in still_active:
                rec = self._jobs.get(jid)
                if rec and rec.status in ("pending", "running"):
                    rec.status = "failed"
                    rec.error = "Job execution was interrupted due to server shutdown or restart."
                    rec.error_category = "SERVER_RESTARTED_INTERRUPTED"
                    rec.failed_stage = rec.current_stage or "unknown"
                    rec.updated_at = now
                    self._repository.update_job(rec)

        self._repository.close()

    @property
    def active_jobs_count(self) -> int:
        """Return number of currently active solve jobs."""
        with self._lock:
            return len(self._active_job_ids)

    def _prune_terminal_jobs(self) -> None:
        """Prune oldest completed or failed jobs when in-memory history exceeds max_job_history."""
        terminal_ids = [
            jid
            for jid, rec in self._jobs.items()
            if rec.status in ("completed", "failed", "unsupported", "inconclusive")
            and jid not in self._active_job_ids
        ]
        terminal_ids.sort(key=lambda jid: self._jobs[jid].created_at)
        prune_count = max(1, len(self._jobs) - self.max_job_history + 5)
        for jid in terminal_ids[:prune_count]:
            self._jobs.pop(jid, None)

    async def create_job(
        self,
        problem_id: int,
        max_repairs: int = 3,
        deps: GraphDependencies | None = None,
    ) -> JobRecord:
        """Initialize a new job record and start the workflow in the background.

        Args:
            problem_id: Numeric LeetCode problem ID.
            max_repairs: Maximum repair attempts for reflection loop.
            deps: Optional graph dependencies for testing or custom handlers.

        Returns:
            JobRecord: Newly registered job record.

        Raises:
            ConcurrencyLimitExceededError: If active concurrent jobs reach max_concurrent_jobs.
        """
        with self._lock:
            if len(self._active_job_ids) >= self.max_concurrent_jobs:
                raise ConcurrencyLimitExceededError(
                    f"Concurrency limit reached ({len(self._active_job_ids)}/{self.max_concurrent_jobs} active solve jobs). "
                    "Please wait for active jobs to complete before submitting new requests."
                )

            if len(self._jobs) >= self.max_job_history:
                self._prune_terminal_jobs()

            job_id = str(uuid.uuid4())
            record = JobRecord(
                job_id=job_id,
                problem_id=problem_id,
                max_repairs=max_repairs,
                max_events=self.max_events_per_job,
            )
            self._jobs[job_id] = record
            self._active_job_ids.add(job_id)

        # Persist newly created job in the repository
        self._repository.create_job(record)

        # Dispatch background worker thread
        thread = threading.Thread(
            target=self._run_job_lifecycle,
            args=(job_id, deps),
            daemon=False,
            name=f"solve-job-{job_id[:8]}",
        )
        with self._lock:
            self._threads[job_id] = thread
        thread.start()
        return record

    async def get_job(self, job_id: str) -> JobRecord | None:
        """Retrieve a job record by ID from active memory or persistent repository."""
        with self._lock:
            rec = self._jobs.get(job_id)
            if rec is not None:
                return rec

        # Check repository if not present in memory
        rec = self._repository.get_job(job_id)
        if rec is not None:
            with self._lock:
                self._jobs[job_id] = rec
        return rec

    def _emit_event(
        self,
        record: JobRecord,
        stage: str,
        event_name: str,
        message: str,
        data: dict[str, Any] | None = None,
    ) -> None:
        """Append an event to the job event log and update timestamp with bounded memory."""
        event = StageEvent(
            job_id=record.job_id,
            stage=stage,
            event=event_name,
            message=message,
            timestamp=_utc_now_iso(),
            data=data,
        )
        with self._lock:
            if len(record.events) >= record.max_events:
                # Retain initial start event and slide window to prevent unbounded memory growth
                record.events = [record.events[0]] + record.events[-(record.max_events - 2) :]
            record.events.append(event)
            record.update_timestamp()

        # Persist event and state
        self._repository.append_event(record.job_id, event)
        self._repository.update_job(record)

    async def subscribe_events(
        self,
        job_id: str,
        poll_interval: float = 0.05,
        max_duration_seconds: float = 300.0,
        yield_heartbeats: bool = False,
        heartbeat_interval: float = 15.0,
    ) -> AsyncGenerator[StageEvent | None, None]:
        """Subscribe to Server-Sent Events for a job, streaming historical and real-time events.

        Args:
            job_id: Solve job identifier.
            poll_interval: Polling frequency in seconds.
            max_duration_seconds: Maximum streaming duration before timeout.

        Yields:
            StageEvent: Chronological sequence of stage events until job completion.
        """
        record = await self.get_job(job_id)
        if not record:
            return

        idx = 0
        loop = asyncio.get_running_loop()
        start_time = loop.time()
        last_activity_time = start_time

        try:
            while True:
                events_to_yield: list[StageEvent] = []
                with self._lock:
                    total_events = len(record.events)
                    if idx < total_events:
                        events_to_yield = list(record.events[idx:])
                        idx = total_events
                    is_terminal = record.status in ("completed", "failed", "unsupported", "inconclusive")

                # If in-memory events are exhausted, also check persistent repository
                if not events_to_yield:
                    repo_events = self._repository.get_events(job_id, offset=idx)
                    if repo_events:
                        events_to_yield = repo_events
                        idx += len(repo_events)

                for evt in events_to_yield:
                    last_activity_time = loop.time()
                    yield evt

                if not events_to_yield and yield_heartbeats and (loop.time() - last_activity_time >= heartbeat_interval):
                    last_activity_time = loop.time()
                    yield None

                if is_terminal and not events_to_yield:
                    break

                if loop.time() - start_time > max_duration_seconds:
                    logger.warning("SSE subscription for job %s timed out after %ds", job_id, max_duration_seconds)
                    break

                await asyncio.sleep(poll_interval)
        except (asyncio.CancelledError, GeneratorExit):
            logger.info("Client disconnected from SSE stream for job %s", job_id)
            return

    def _run_job_lifecycle(self, job_id: str, deps: GraphDependencies | None = None) -> None:
        """Execute the LangGraph workflow synchronously in a background thread."""
        with self._lock:
            record = self._jobs.get(job_id)
            if not record or record.status != "pending":
                # Guard against duplicate or missing execution
                return
            record.status = "running"
            record.current_stage = "fetch_problem"

        self._repository.update_job(record)

        self._emit_event(
            record,
            stage="fetch_problem",
            event_name="stage_started",
            message=f"Starting solve pipeline for LeetCode Problem #{record.problem_id}.",
        )

        try:
            if deps is None:
                from app.config import get_settings
                deps = GraphDependencies(settings=get_settings())

            workflow = create_leetforge_workflow(deps=deps, max_repair_attempts=record.max_repairs)
            initial_state = create_initial_state(record.problem_id, max_repair_attempts=record.max_repairs)

            stage_started_at = time.perf_counter()
            for update in workflow.stream(initial_state, stream_mode="updates"):
                for node_name, node_output in update.items():
                    elapsed_ms = (time.perf_counter() - stage_started_at) * 1000
                    logger.info(
                        "LeetForge workflow stage=%s duration_ms=%.1f job_id=%s",
                        node_name,
                        elapsed_ms,
                        job_id,
                    )
                    stage_started_at = time.perf_counter()
                    record.current_stage = node_name

                    if node_name == "fetch_problem":
                        prob = node_output.get("problem")
                        err = node_output.get("error")
                        if prob:
                            record.problem = prob
                            self._emit_event(
                                record,
                                stage=node_name,
                                event_name="stage_completed",
                                message=f"Retrieved '{prob.title}' ({prob.difficulty}).",
                                data={"title": prob.title, "difficulty": prob.difficulty, "slug": prob.slug},
                            )
                        elif err:
                            record.error = err
                            record.error_category = node_output.get("error_category", "PROBLEM_NOT_FOUND")
                            record.failed_stage = "fetch_problem"
                            self._emit_event(
                                record,
                                stage=node_name,
                                event_name="stage_failed",
                                message=f"Problem retrieval failed: {err}",
                                data={
                                    "error": err,
                                    "error_category": record.error_category,
                                    "failed_stage": "fetch_problem",
                                },
                            )

                    elif node_name == "generate_solutions":
                        sols = node_output.get("solutions")
                        err = node_output.get("error")
                        if sols:
                            record.solutions = sols
                            self._emit_event(
                                record,
                                stage=node_name,
                                event_name="stage_completed",
                                message=f"Generated {sols.brute_force.approach_name} and {sols.optimized.approach_name}.",
                                data={
                                    "brute_force": sols.brute_force.approach_name,
                                    "optimized": sols.optimized.approach_name,
                                },
                            )
                        elif err:
                            record.error = err
                            record.error_category = node_output.get("error_category", "LLM_GENERATION_FAILED")
                            record.failed_stage = "generate_solutions"
                            self._emit_event(
                                record,
                                stage=node_name,
                                event_name="stage_failed",
                                message=f"Solution generation failed: {err}",
                                data={
                                    "error": err,
                                    "error_category": record.error_category,
                                    "failed_stage": "generate_solutions",
                                },
                            )

                    elif node_name == "generate_tests":
                        tgen = node_output.get("test_generation")
                        err = node_output.get("error")
                        if tgen:
                            record.test_generation = tgen
                            official_count = sum(1 for t in tgen.test_cases if t.source == "official_example")
                            ai_count = sum(1 for t in tgen.test_cases if t.source == "ai_generated")
                            self._emit_event(
                                record,
                                stage=node_name,
                                event_name="stage_completed",
                                message=f"Prepared {len(tgen.test_cases)} tests ({official_count} official, {ai_count} AI).",
                                data={
                                    "total_tests": len(tgen.test_cases),
                                    "official": official_count,
                                    "ai": ai_count,
                                    "supported": tgen.harness_contract.is_supported_for_execution if tgen.harness_contract else False,
                                },
                            )
                        elif err:
                            record.error = err
                            record.error_category = node_output.get("error_category", "LLM_GENERATION_FAILED")
                            record.failed_stage = "generate_tests"
                            self._emit_event(
                                record,
                                stage=node_name,
                                event_name="stage_failed",
                                message=f"Test generation failed: {err}",
                                data={
                                    "error": err,
                                    "error_category": record.error_category,
                                    "failed_stage": "generate_tests",
                                },
                            )

                    elif node_name == "evaluate_candidates":
                        eval_summary = node_output.get("evaluation")
                        if eval_summary:
                            record.evaluation = eval_summary
                            if eval_summary.overall_verdict == VerificationVerdict.NOT_PERFORMED:
                                message = "Evaluation: Verification not performed (code execution disabled)."
                            else:
                                message = (
                                    f"Evaluation: {eval_summary.overall_verdict.value} "
                                    f"({eval_summary.official_cases_passed}/{eval_summary.official_cases_evaluated} official passed, "
                                    f"{eval_summary.differential_agreements} differential agreements)."
                                )
                            self._emit_event(
                                record,
                                stage=node_name,
                                event_name="stage_completed",
                                message=message,
                                data={
                                    "verdict": eval_summary.overall_verdict.value,
                                    "official_passed": eval_summary.official_cases_passed,
                                    "official_total": eval_summary.official_cases_evaluated,
                                    "differential_agreements": eval_summary.differential_agreements,
                                    "differential_mismatches": eval_summary.differential_mismatches,
                                },
                            )

                    elif node_name == "analyze_failure":
                        diag = node_output.get("failure_diagnostic")
                        r_status = node_output.get("repair_status", "not_needed")
                        record.repair_status = r_status
                        if diag:
                            self._emit_event(
                                record,
                                stage=node_name,
                                event_name="stage_completed",
                                message=f"Failure analysis: {diag.failure_type.value} (repairable: {diag.is_repairable}, status: {r_status}).",
                                data={
                                    "failure_type": diag.failure_type.value,
                                    "target": diag.candidate_type,
                                    "is_repairable": diag.is_repairable,
                                    "repair_status": r_status,
                                },
                            )

                    elif node_name == "reflect_and_repair":
                        history = node_output.get("repair_history") or []
                        attempts = node_output.get("repair_attempts", 0)
                        record.repair_attempts = attempts
                        record.repair_history = history
                        if history:
                            last_attempt = history[-1]
                            self._emit_event(
                                record,
                                stage=node_name,
                                event_name="stage_completed",
                                message=f"Repair attempt #{attempts} ({last_attempt.candidate_type}) status: {last_attempt.generation_status}.",
                                data={
                                    "attempt_number": attempts,
                                    "candidate_type": last_attempt.candidate_type,
                                    "generation_status": last_attempt.generation_status,
                                },
                            )

                    elif node_name == "finalize_result":
                        final_status = node_output.get("status", "completed")
                        record.status = final_status
                        record.error = node_output.get("error")
                        record.error_category = node_output.get("error_category") or record.error_category
                        record.failed_stage = node_output.get("failed_stage") or record.failed_stage
                        warns = node_output.get("warnings") or []
                        record.warnings.extend(warns)
                        self._emit_event(
                            record,
                            stage=node_name,
                            event_name="job_completed" if final_status == "completed" else "job_failed",
                            message=f"Solve workflow completed with final status '{final_status}'.",
                            data={
                                "status": final_status,
                                "error": record.error,
                                "error_category": record.error_category,
                                "failed_stage": record.failed_stage,
                            },
                        )

            # Ensure terminal status is reflected
            if record.status == "running":
                record.status = "completed"

        except Exception as exc:
            logger.exception("Unexpected error in solve job %s: %s", job_id, exc)
            record.status = "failed"
            record.error = str(exc)
            record.error_category = "UNEXPECTED_EXCEPTION"
            record.failed_stage = record.current_stage or "finalize_result"
            self._emit_event(
                record,
                stage="finalize_result",
                event_name="job_failed",
                message=f"Fatal workflow exception: {exc}",
                data={
                    "error": str(exc),
                    "error_category": record.error_category,
                    "failed_stage": record.failed_stage,
                },
            )
        finally:
            with self._lock:
                self._active_job_ids.discard(job_id)
                self._threads.pop(job_id, None)
                record.update_timestamp()
            self._repository.update_job(record)


# Default singleton instance
_job_manager: JobManager | None = None


def get_job_manager() -> JobManager:
    """Retrieve the application-wide JobManager singleton."""
    global _job_manager
    if _job_manager is None:
        from app.config import get_settings
        from app.repositories.factory import create_job_repository

        settings = get_settings()
        repo = create_job_repository(
            database_url=settings.get_database_url(),
            max_history=settings.max_jobs_history,
            max_events=settings.max_event_history_per_job,
        )
        _job_manager = JobManager(
            max_concurrent_jobs=settings.max_concurrent_jobs,
            max_job_history=settings.max_jobs_history,
            max_events_per_job=settings.max_event_history_per_job,
            repository=repo,
        )
        _job_manager.initialize()
    return _job_manager


__all__ = [
    "JobManager",
    "JobRecord",
    "get_job_manager",
]
