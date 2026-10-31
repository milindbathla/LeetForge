"""Tests for /api/v1/solves endpoints (security, validation, concurrency, and SSE streaming)."""

import asyncio
import json
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient
import pytest

from app.api.jobs import JobManager, JobRecord, get_job_manager
from app.api.schemas import (
    SolveJobCreateResponse,
    SolveJobStatusResponse,
    StageEvent,
)
from app.config import Settings, get_settings
from app.main import app

client = TestClient(app)


def test_create_solve_job_disabled_by_default() -> None:
    """Verify POST /api/v1/solves returns HTTP 202 even when code execution is disabled (AI-only mode)."""
    settings = get_settings()
    with patch.object(settings, "enable_code_execution", False):
        with patch.object(JobManager, "_run_job_lifecycle", new_callable=MagicMock):
            response = client.post("/api/v1/solves", json={"problem_id": 1, "max_repairs": 3})

    assert response.status_code == 202
    data = response.json()
    validated = SolveJobCreateResponse.model_validate(data)
    assert validated.problem_id == 1
    assert validated.status == "pending"
    assert len(validated.job_id) > 10


def test_create_solve_job_explicit_enablement() -> None:
    """Verify POST /api/v1/solves returns HTTP 202 when code execution is explicitly enabled."""
    settings = get_settings()
    with patch.object(settings, "enable_code_execution", True):
        with patch.object(JobManager, "_run_job_lifecycle", new_callable=MagicMock):
            response = client.post("/api/v1/solves", json={"problem_id": 1, "max_repairs": 3})

    assert response.status_code == 202
    data = response.json()
    validated = SolveJobCreateResponse.model_validate(data)
    assert validated.problem_id == 1
    assert validated.status == "pending"
    assert len(validated.job_id) > 10


def test_create_solve_job_repair_limits_0_1_3() -> None:
    """Verify POST /api/v1/solves accepts repair limits of 0, 1, and 3."""
    settings = get_settings()
    manager = get_job_manager()
    with patch.object(settings, "enable_code_execution", True):
        with patch.object(JobManager, "_run_job_lifecycle", new_callable=MagicMock):
            for repairs in (0, 1, 3):
                with manager._lock:
                    manager._active_job_ids.clear()
                response = client.post("/api/v1/solves", json={"problem_id": 1, "max_repairs": repairs})
                assert response.status_code == 202, f"Failed for max_repairs={repairs}: {response.text}"


def test_create_solve_job_repair_limits_invalid() -> None:
    """Verify POST /api/v1/solves rejects negative values and values exceeding 3 with HTTP 422."""
    settings = get_settings()
    with patch.object(settings, "enable_code_execution", True):
        # Negative repairs
        res_neg = client.post("/api/v1/solves", json={"problem_id": 1, "max_repairs": -1})
        assert res_neg.status_code == 422

        # Exceeds max 3
        res_high = client.post("/api/v1/solves", json={"problem_id": 1, "max_repairs": 4})
        assert res_high.status_code == 422

        res_very_high = client.post("/api/v1/solves", json={"problem_id": 1, "max_repairs": 10})
        assert res_very_high.status_code == 422


def test_create_solve_job_exceeds_server_repair_budget() -> None:
    """Verify server configuration remains authoritative when request exceeds server budget."""
    settings = get_settings()
    with patch.object(settings, "enable_code_execution", True):
        with patch.object(settings, "max_repair_budget", 1):
            # Client asks for 2, which is valid schema (<=3), but server budget is 1
            response = client.post("/api/v1/solves", json={"problem_id": 1, "max_repairs": 2})
            assert response.status_code == 400
            assert "exceeds server maximum repair budget" in response.json()["detail"].lower()


def test_create_solve_job_invalid_problem_id() -> None:
    """Verify POST /api/v1/solves rejects invalid problem IDs."""
    settings = get_settings()
    with patch.object(settings, "enable_code_execution", True):
        response_zero = client.post("/api/v1/solves", json={"problem_id": 0})
        assert response_zero.status_code in (400, 422)

        response_neg = client.post("/api/v1/solves", json={"problem_id": -10})
        assert response_neg.status_code in (400, 422)


def test_concurrency_limit_rejection_and_capacity_release() -> None:
    """Verify excess concurrent jobs are rejected with HTTP 429 and capacity is released upon completion."""
    manager = get_job_manager()
    settings = get_settings()

    with patch.object(settings, "enable_code_execution", True):
        with patch.object(manager, "max_concurrent_jobs", 2):
            # Clear any active jobs
            with manager._lock:
                manager._active_job_ids.clear()

            with patch.object(JobManager, "_run_job_lifecycle", new_callable=MagicMock):
                res1 = client.post("/api/v1/solves", json={"problem_id": 1})
                assert res1.status_code == 202
                job1_id = res1.json()["job_id"]

                res2 = client.post("/api/v1/solves", json={"problem_id": 2})
                assert res2.status_code == 202
                job2_id = res2.json()["job_id"]

                # Third concurrent job should be rejected with 429
                res3 = client.post("/api/v1/solves", json={"problem_id": 3})
                assert res3.status_code == 429
                assert "concurrency limit reached" in res3.json()["detail"].lower()

                # Simulate job1 finishing and releasing capacity
                with manager._lock:
                    manager._active_job_ids.discard(job1_id)
                    manager._jobs[job1_id].status = "completed"

                # Now a new job should be accepted
                res4 = client.post("/api/v1/solves", json={"problem_id": 4})
                assert res4.status_code == 202
                job4_id = res4.json()["job_id"]

                # Clean up active job IDs
                with manager._lock:
                    manager._active_job_ids.discard(job2_id)
                    manager._active_job_ids.discard(job4_id)


def test_capacity_released_after_failure() -> None:
    """Verify that worker capacity is reliably released even if workflow encounters an exception."""
    manager = JobManager(max_concurrent_jobs=1)
    record = JobRecord("test-failing-job", problem_id=1)
    with manager._lock:
        manager._jobs[record.job_id] = record
        manager._active_job_ids.add(record.job_id)

    # Force an exception in _run_job_lifecycle by passing a broken deps
    broken_deps = MagicMock()
    broken_deps.fetch_problem_fn.side_effect = RuntimeError("Simulated crash")

    manager._run_job_lifecycle(record.job_id, deps=broken_deps)

    # Active jobs must be 0 after failure
    assert manager.active_jobs_count == 0
    assert record.status == "failed"
    assert "Simulated crash" in (record.error or "")


def test_prevent_duplicate_execution() -> None:
    """Verify that invoking _run_job_lifecycle more than once does not duplicate execution."""
    manager = JobManager()
    record = JobRecord("test-duplicate-job", problem_id=1)
    record.status = "running"  # Already running
    with manager._lock:
        manager._jobs[record.job_id] = record

    mock_deps = MagicMock()
    manager._run_job_lifecycle(record.job_id, deps=mock_deps)

    # mock_deps should never have been invoked because status was not 'pending'
    mock_deps.fetch_problem_fn.assert_not_called()


def test_get_solve_job_status_not_found() -> None:
    """Verify GET /api/v1/solves/{job_id} returns 404 for unknown job ID."""
    response = client.get("/api/v1/solves/nonexistent-uuid-12345")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


def test_get_solve_job_status_success() -> None:
    """Verify GET /api/v1/solves/{job_id} returns populated status response."""
    manager = get_job_manager()
    record = JobRecord(job_id="test-job-uuid-1", problem_id=1, max_repairs=3)
    record.status = "running"
    record.current_stage = "generate_solutions"
    record.warnings = ["Test warning 1"]
    manager._jobs[record.job_id] = record

    response = client.get(f"/api/v1/solves/{record.job_id}")
    assert response.status_code == 200
    data = response.json()
    validated = SolveJobStatusResponse.model_validate(data)
    assert validated.job_id == record.job_id
    assert validated.problem_id == 1
    assert validated.status == "running"
    assert validated.current_stage == "generate_solutions"
    assert validated.warnings == ["Test warning 1"]


def test_stream_solve_job_events_not_found() -> None:
    """Verify GET /api/v1/solves/{job_id}/events returns 404 for unknown job ID."""
    response = client.get("/api/v1/solves/nonexistent-uuid-12345/events")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


def test_stream_solve_job_events_replays_history() -> None:
    """Verify SSE endpoint streams historical and termination events."""
    manager = get_job_manager()
    record = JobRecord(job_id="test-job-uuid-sse", problem_id=1, max_repairs=3)
    record.status = "completed"
    record.current_stage = "finalize_result"

    # Add historical events
    event1 = StageEvent(
        job_id=record.job_id,
        stage="fetch_problem",
        event="stage_completed",
        message="Fetched problem metadata",
    )
    event2 = StageEvent(
        job_id=record.job_id,
        stage="finalize_result",
        event="job_completed",
        message="Solve workflow completed successfully.",
    )
    record.events = [event1, event2]
    manager._jobs[record.job_id] = record

    with client.stream("GET", f"/api/v1/solves/{record.job_id}/events") as response:
        assert response.status_code == 200
        assert "text/event-stream" in response.headers["content-type"]
        lines = [line for line in response.iter_lines() if line.startswith("data: ")]

    assert len(lines) == 2
    parsed_1 = json.loads(lines[0].removeprefix("data: "))
    assert parsed_1["stage"] == "fetch_problem"
    assert parsed_1["event"] == "stage_completed"

    parsed_2 = json.loads(lines[1].removeprefix("data: "))
    assert parsed_2["stage"] == "finalize_result"
    assert parsed_2["event"] == "job_completed"


def test_stream_solve_job_events_failure_terminal_delivery() -> None:
    """Verify SSE endpoint delivers job_failed event on failure."""
    manager = get_job_manager()
    record = JobRecord(job_id="test-job-uuid-fail", problem_id=1, max_repairs=3)
    record.status = "failed"
    record.current_stage = "finalize_result"
    record.error = "Upstream connection error"

    fail_event = StageEvent(
        job_id=record.job_id,
        stage="finalize_result",
        event="job_failed",
        message="Solve workflow failed.",
        data={"error": record.error},
    )
    record.events = [fail_event]
    manager._jobs[record.job_id] = record

    with client.stream("GET", f"/api/v1/solves/{record.job_id}/events") as response:
        assert response.status_code == 200
        lines = [line for line in response.iter_lines() if line.startswith("data: ")]

    assert len(lines) == 1
    parsed = json.loads(lines[0].removeprefix("data: "))
    assert parsed["event"] == "job_failed"
    assert parsed["data"]["error"] == "Upstream connection error"


def test_stream_solve_job_events_heartbeats_on_idle() -> None:
    """Verify SSE comments are emitted when a running job experiences idle periods without polluting history."""
    manager = get_job_manager()
    record = JobRecord(job_id="test-job-uuid-heartbeat", problem_id=1, max_repairs=3)
    record.status = "running"
    record.current_stage = "generate_solutions"
    manager._jobs[record.job_id] = record

    async def _test():
        heartbeats = []
        async for item in manager.subscribe_events(
            record.job_id,
            poll_interval=0.01,
            yield_heartbeats=True,
            heartbeat_interval=0.05,
            max_duration_seconds=0.15,
        ):
            if item is None:
                heartbeats.append(": heartbeat\n\n")

        assert len(heartbeats) >= 1
        # Event history must not be polluted with heartbeats
        assert len(record.events) == 0

    asyncio.run(_test())


def test_zero_repairs_disables_reflection_loop() -> None:
    """Verify that setting max_repairs=0 sets repair_status='disabled' and halts before reflection."""
    from app.agents.failure_analyzer import FailureDiagnostic, FailureType
    from app.graph.state import create_initial_state
    from app.graph.workflow import create_leetforge_workflow
    from app.models.evaluation import EvaluationSummary, VerificationVerdict

    # Mock dependencies with failing evaluation that is normally repairable
    mock_deps = MagicMock()
    mock_deps.fetch_problem_fn.return_value = MagicMock(
        title="Mock Problem",
        difficulty="Easy",
        slug="mock",
        constraints=[],
        cpp_starter_code="class Solution {};",
    )
    mock_deps.generate_solutions_fn.return_value = MagicMock()
    mock_deps.generate_tests_fn.return_value = MagicMock()

    mock_eval = EvaluationSummary(
        problem_id=1,
        title="Mock Problem",
        slug="mock",
        overall_verdict=VerificationVerdict.OFFICIAL_EXAMPLE_FAILED,
        official_cases_evaluated=1,
        official_cases_passed=0,
        differential_cases_evaluated=0,
        differential_agreements=0,
        differential_mismatches=0,
        brute_force_passed=False,
        optimized_passed=False,
        confidence_assessment="Official test failed",
    )
    mock_deps.evaluate_fn.return_value = mock_eval

    mock_diag = FailureDiagnostic(
        failure_type=FailureType.OFFICIAL_EXAMPLE_MISMATCH,
        candidate_type="optimized",
        is_repairable=True,
        summary="Mismatch on example 1",
    )
    mock_deps.analyze_failure_fn.return_value = mock_diag

    # Create workflow with max_repair_attempts=0
    wf = create_leetforge_workflow(deps=mock_deps, max_repair_attempts=0)
    initial_state = create_initial_state(1, max_repair_attempts=0)

    final_state = wf.invoke(initial_state)

    # Reflection agent must never have been called!
    mock_deps.reflect_and_repair_fn.assert_not_called()
    assert final_state["repair_status"] == "disabled"
    assert any("disabled" in w.lower() for w in final_state.get("warnings", []))


def test_no_diagnostic_fixture_leakage() -> None:
    """Verify standard API background worker does not substitute reference solutions on error."""
    manager = JobManager(max_concurrent_jobs=1)
    record = JobRecord("test-leakage-check", problem_id=1, max_repairs=0)
    with manager._lock:
        manager._jobs[record.job_id] = record

    mock_deps = MagicMock()
    mock_deps.fetch_problem_fn.return_value = MagicMock(
        title="Mock Problem",
        difficulty="Easy",
        slug="mock",
        constraints=[],
        cpp_starter_code="class Solution {};",
    )
    mock_deps.generate_solutions_fn.side_effect = RuntimeError("429 RESOURCE_EXHAUSTED")

    manager._run_job_lifecycle(record.job_id, deps=mock_deps)

    # Must NOT substitute a hardcoded reference candidate into normal API state
    assert record.solutions is None
    assert "Gemini API quota exceeded" in (record.error or "")
    assert record.error_category == "GEMINI_QUOTA_EXCEEDED"
    assert record.failed_stage == "generate_solutions"
    assert record.status == "failed"

