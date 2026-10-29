"""Tests for job persistence, SQL/In-Memory repositories, restart recovery, and deployment CORS."""

import json
from pathlib import Path
import tempfile
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient
import pytest

from app.api.jobs import JobManager
from app.api.schemas import StageEvent
from app.config import Settings
from app.leetcode.schemas import LeetCodeProblem
from app.main import app, create_app
from app.models.evaluation import EvaluationSummary, TestCaseEvaluation, VerificationVerdict
from app.models.job import JobRecord
from app.models.reflection import FailureType, RepairAttempt
from app.models.solution import AlgorithmSolution, SolutionGenerationResult
from app.models.test_case import ComparisonStrategy, HarnessContract, TestCase, TestGenerationResult
from app.repositories.base import JobRepository
from app.repositories.factory import create_job_repository
from app.repositories.in_memory import InMemoryJobRepository
from app.repositories.sql import SQLJobRepository


def _make_sample_record(job_id: str = "test-job-123", problem_id: int = 1) -> JobRecord:
    record = JobRecord(
        job_id=job_id,
        problem_id=problem_id,
        max_repairs=3,
        max_events=50,
        status="running",
        current_stage="evaluating",
    )
    record.problem = LeetCodeProblem(
        problem_id=problem_id,
        slug="two-sum",
        title="Two Sum",
        difficulty="Easy",
        content="Given an array of integers nums and an integer target...",
        constraints=["1 <= nums.length <= 100"],
        examples=[],
        cpp_starter_code="class Solution {\npublic:\n    vector<int> twoSum(vector<int>& nums, int target) {\n        return {};\n    }\n};",
    )
    record.solutions = SolutionGenerationResult(
        problem_id=problem_id,
        title="Two Sum",
        slug="two-sum",
        brute_force=AlgorithmSolution(
            approach_name="Brute Force",
            explanation="Brute force O(n^2)",
            code="class Solution {\npublic:\n    vector<int> twoSum(vector<int>& nums, int target) {\n        return {0, 1};\n    }\n};",
            time_complexity="O(n^2)",
            space_complexity="O(1)",
        ),
        optimized=AlgorithmSolution(
            approach_name="Hash Map",
            explanation="Hash map O(n)",
            code="class Solution {\npublic:\n    vector<int> twoSum(vector<int>& nums, int target) {\n        return {0, 1};\n    }\n};",
            time_complexity="O(n)",
            space_complexity="O(n)",
        ),
        starter_code_used="class Solution { ... };",
    )
    record.test_generation = TestGenerationResult(
        problem_id=problem_id,
        test_cases=[
            TestCase(
                id="case_1",
                name="Official example 1",
                category="official_example",
                input_data="[2, 7, 11, 15], 9",
                expected_output="[0, 1]",
                expected_output_status="official",
                source="official_example",
            )
        ],
        harness_contract=HarnessContract(
            problem_id=1,
            method_name="twoSum",
            return_type="vector<int>",
            comparison_strategy=ComparisonStrategy.EXACT_MATCH,
            is_supported_for_execution=True,
        ),
    )
    record.evaluation = EvaluationSummary(
        problem_id=problem_id,
        overall_verdict=VerificationVerdict.OFFICIAL_EXAMPLES_PASSED,
        confidence_assessment="All official test examples passed successfully.",
        official_cases_evaluated=1,
        official_cases_passed=1,
        case_evaluations=[
            TestCaseEvaluation(
                test_case_id="case_1",
                name="case_1",
                category="official_example",
                source="official_example",
                expected_output_status="official",
                official_passed=True,
                verdict="passed",
                actual_output="[0, 1]",
                expected_output="[0, 1]",
            )
        ],
        differential_agreements=1,
        differential_mismatches=0,
    )
    record.repair_attempts = 1
    record.repair_status = "repaired"
    record.repair_history = [
        RepairAttempt(
            attempt_number=1,
            candidate_type="optimized",
            failure_type=FailureType.RUNTIME_ERROR,
            original_code="class Solution { public: vector<int> twoSum(vector<int>& nums, int target) { return {}; } };",
            corrected_code="class Solution { public: vector<int> twoSum(vector<int>& nums, int target) { return {0, 1}; } };",
            reflection_analysis="Missing index check",
            generation_status="success",
            evaluation_verdict="passed",
        )
    ]
    record.warnings = ["Potential memory usage warning"]
    return record


class TestInMemoryJobRepository:
    def test_crud_and_events(self) -> None:
        repo = InMemoryJobRepository(max_history=10, max_events=10)
        record = _make_sample_record("job-mem-1", 1)

        repo.create_job(record)
        fetched = repo.get_job("job-mem-1")
        assert fetched is not None
        assert fetched.job_id == "job-mem-1"
        assert fetched.problem is not None
        assert fetched.problem.title == "Two Sum"

        event = StageEvent(
            job_id="job-mem-1",
            stage="generation",
            event="solutions_generated",
            message="Solutions ready",
            timestamp="2026-10-29T12:00:00Z",
            data={"count": 1},
        )
        repo.append_event("job-mem-1", event)

        events = repo.get_events("job-mem-1")
        assert len(events) == 1
        assert events[0].event == "solutions_generated"

    def test_job_and_event_pruning(self) -> None:
        repo = InMemoryJobRepository(max_history=2, max_events=2)
        j1 = _make_sample_record("j1", 1)
        j1.status = "completed"
        j2 = _make_sample_record("j2", 2)
        j2.status = "completed"
        j3 = _make_sample_record("j3", 3)
        j3.status = "completed"

        repo.create_job(j1)
        repo.create_job(j2)
        repo.create_job(j3)

        # j1 should be evicted due to max_history=2
        assert repo.get_job("j1") is None
        assert repo.get_job("j2") is not None
        assert repo.get_job("j3") is not None

        # Test event pruning
        for i in range(5):
            repo.append_event(
                "j3",
                StageEvent(
                    job_id="j3",
                    stage="stage",
                    event=f"ev_{i}",
                    message=f"msg {i}",
                    timestamp="2026-10-29T12:00:00Z",
                ),
            )
        events = repo.get_events("j3")
        assert len(events) == 2
        assert events[-1].event == "ev_4"

    def test_interrupted_recovery(self) -> None:
        repo = InMemoryJobRepository()
        r1 = _make_sample_record("j-run", 1)
        r1.status = "running"
        r2 = _make_sample_record("j-done", 2)
        r2.status = "completed"

        repo.create_job(r1)
        repo.create_job(r2)

        recovered = repo.recover_interrupted_jobs()
        assert recovered == 1

        rec1 = repo.get_job("j-run")
        assert rec1.status == "failed"
        assert rec1.error_category == "SERVER_RESTARTED_INTERRUPTED"

        rec2 = repo.get_job("j-done")
        assert rec2.status == "completed"


class TestSQLJobRepository:
    def test_postgres_url_normalization(self) -> None:
        """Verify postgres:// is rewritten to postgresql:// without failing init."""
        with patch("psycopg2.pool.ThreadedConnectionPool") as mock_pool:
            with patch.object(SQLJobRepository, "_init_schema") as mock_schema:
                repo = SQLJobRepository("postgres://user:pass@ep-render-db.render.com/dbname")
                assert repo._is_postgres is True
                assert repo._database_url.startswith("postgresql://")
                mock_pool.assert_called_once()
                mock_schema.assert_called_once()

    def test_sqlite_persistence_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            db_url = f"sqlite:///{db_path}"

            repo = SQLJobRepository(database_url=db_url)
            try:
                orig_record = _make_sample_record("sql-job-1", 1)
                repo.create_job(orig_record)

                # Persist event
                event = StageEvent(
                    job_id="sql-job-1",
                    stage="evaluating",
                    event="eval_finished",
                    message="All test cases passed",
                    timestamp="2026-10-29T12:05:00Z",
                    data={"score": 100},
                )
                repo.append_event("sql-job-1", event)

                # Retrieve through fresh repository connection
                repo2 = SQLJobRepository(database_url=db_url)
                try:
                    fetched = repo2.get_job("sql-job-1")

                    assert fetched is not None
                    assert fetched.job_id == "sql-job-1"
                    assert fetched.problem.title == "Two Sum"
                    assert fetched.solutions.brute_force.approach_name == "Brute Force"
                    assert fetched.solutions.optimized.approach_name == "Hash Map"
                    assert len(fetched.test_generation.test_cases) == 1
                    assert fetched.evaluation.official_cases_passed == 1
                    assert fetched.repair_attempts == 1
                    assert fetched.repair_history[0].reflection_analysis == "Missing index check"
                    assert fetched.warnings == ["Potential memory usage warning"]
                    assert len(fetched.events) == 1
                    assert fetched.events[0].event == "eval_finished"
                finally:
                    repo2.close()
            finally:
                repo.close()

    def test_count_active_jobs(self) -> None:
        repo = SQLJobRepository("sqlite:///:memory:")
        try:
            r1 = _make_sample_record("j1", 1)
            r1.status = "pending"
            r2 = _make_sample_record("j2", 2)
            r2.status = "running"
            r3 = _make_sample_record("j3", 3)
            r3.status = "completed"

            repo.create_job(r1)
            repo.create_job(r2)
            repo.create_job(r3)

            assert repo.count_active_jobs() == 2
        finally:
            repo.close()

    def test_interrupted_recovery_sql(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "recovery.db"
            repo = SQLJobRepository(f"sqlite:///{db_path}")
            try:
                r_pending = _make_sample_record("j-pending", 1)
                r_pending.status = "pending"
                r_running = _make_sample_record("j-running", 2)
                r_running.status = "running"
                r_completed = _make_sample_record("j-completed", 3)
                r_completed.status = "completed"
                r_failed = _make_sample_record("j-failed", 4)
                r_failed.status = "failed"

                repo.create_job(r_pending)
                repo.create_job(r_running)
                repo.create_job(r_completed)
                repo.create_job(r_failed)
            finally:
                repo.close()

            # Simulate restart on new repository instance
            restart_repo = SQLJobRepository(f"sqlite:///{db_path}")
            try:
                recovered_count = restart_repo.recover_interrupted_jobs()

                assert recovered_count == 2

                p_rec = restart_repo.get_job("j-pending")
                assert p_rec.status == "failed"
                assert p_rec.error_category == "SERVER_RESTARTED_INTERRUPTED"
                assert any(ev.event == "job_failed" for ev in p_rec.events)

                r_rec = restart_repo.get_job("j-running")
                assert r_rec.status == "failed"
                assert r_rec.error_category == "SERVER_RESTARTED_INTERRUPTED"

                c_rec = restart_repo.get_job("j-completed")
                assert c_rec.status == "completed"

                f_rec = restart_repo.get_job("j-failed")
                assert f_rec.status == "failed"
                assert f_rec.error_category != "SERVER_RESTARTED_INTERRUPTED"
            finally:
                restart_repo.close()


class TestJobManagerRestartAndPersistence:
    @pytest.mark.anyio
    async def test_job_manager_restart_recovery(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "manager.db"
            db_url = f"sqlite:///{db_path}"

            # First manager instance
            repo1 = SQLJobRepository(db_url)
            manager1 = JobManager(repository=repo1)
            manager1.initialize()

            # Record a running job
            rec = _make_sample_record("job-to-recover", 1)
            rec.status = "running"
            repo1.create_job(rec)
            manager1.shutdown(timeout=0.1)

            # Second manager instance simulating server restart
            repo2 = SQLJobRepository(db_url)
            manager2 = JobManager(repository=repo2)
            manager2.initialize()

            try:
                recovered_job = await manager2.get_job("job-to-recover")
                assert recovered_job is not None
                assert recovered_job.status == "failed"
                assert recovered_job.error_category == "SERVER_RESTARTED_INTERRUPTED"
            finally:
                manager2.shutdown(timeout=0.1)


class TestCorsAndDeploymentConfig:
    def test_cors_headers_with_frontend_origins(self) -> None:
        """Verify CORS headers respond correctly to configured Vercel origins."""
        test_settings = Settings(
            database_url=None,
            frontend_origins="https://leetforge-demo.vercel.app,https://staging.vercel.app",
        )
        custom_app = create_app(test_settings)
        test_client = TestClient(custom_app)

        # Allowed origin preflight
        res_allowed = test_client.options(
            "/health",
            headers={
                "Origin": "https://leetforge-demo.vercel.app",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert res_allowed.headers.get("access-control-allow-origin") == "https://leetforge-demo.vercel.app"

        # Disallowed origin preflight
        res_disallowed = test_client.options(
            "/health",
            headers={
                "Origin": "https://unauthorized-site.com",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert res_disallowed.headers.get("access-control-allow-origin") is None
