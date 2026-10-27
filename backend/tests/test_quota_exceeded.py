"""Offline regression tests simulating Gemini HTTP 429 quota exhaustion."""

import asyncio
from unittest.mock import MagicMock, patch
import pytest

from app.agents.solution_generator import generate_solutions
from app.api.jobs import JobManager
from app.graph.nodes import GraphDependencies
from app.graph.state import create_initial_state
from app.graph.workflow import create_leetforge_workflow
from app.leetcode.schemas import LeetCodeProblem
from app.llm.errors import ErrorCategory, SolutionGenerationError, classify_llm_exception
from app.models.solution import AlgorithmSolution, SolutionGenerationResult


@pytest.fixture
def sample_problem() -> LeetCodeProblem:
    """Fixture providing a standard LeetCode problem."""
    return LeetCodeProblem(
        problem_id=1,
        title="Two Sum",
        slug="two-sum",
        difficulty="Easy",
        description_html="<p>Given an array of integers nums and an integer target...</p>",
        description_text="Given an array of integers nums and an integer target...",
        constraints=["2 <= nums.length <= 10^4"],
        examples=[{"input": "nums = [2,7,11,15], target = 9", "output": "[0,1]"}],
        example_testcases="[2,7,11,15]\n9",
        cpp_starter_code="class Solution {\npublic:\n    vector<int> twoSum(vector<int>& nums, int target) {\n    }\n};",
        topic_tags=["Array", "Hash Table"],
        is_paid_only=False,
        source_url="https://leetcode.com/problems/two-sum/",
    )


class MockResourceExhausted(Exception):
    """Simulated Google API ResourceExhausted exception."""
    pass


def test_classify_llm_exception_gemini_429_quota():
    """Verify classification of Gemini 429 RESOURCE_EXHAUSTED daily quota error."""
    raw_error = MockResourceExhausted(
        "429 RESOURCE_EXHAUSTED: Quota exceeded for metric: generativelanguage.googleapis.com/daily_requests, free_tier. "
        "Please check your quota limits at https://console.cloud.google.com"
    )

    category, user_msg, is_retryable = classify_llm_exception(raw_error, operation="Solution generation")

    assert category == ErrorCategory.GEMINI_QUOTA_EXCEEDED
    assert "Gemini API quota exceeded" in user_msg
    assert "temporarily unavailable" in user_msg
    assert is_retryable is False  # Must not retry when daily free tier is exhausted


def test_solution_generator_aborts_immediately_on_quota_exhaustion(sample_problem):
    """Verify that solution generator does not loop retries when daily quota is exhausted."""
    mock_runnable = MagicMock()
    mock_runnable.invoke.side_effect = MockResourceExhausted(
        "429 RESOURCE_EXHAUSTED: free tier daily quota exceeded"
    )

    mock_client = MagicMock()
    mock_client.with_structured_output.return_value = mock_runnable

    with patch("app.agents.solution_generator.get_gemini_client", return_value=mock_client):
        with pytest.raises(SolutionGenerationError) as exc_info:
            generate_solutions(sample_problem, max_attempts=3)

    # Must fail on the FIRST attempt without retrying all 3 times
    assert mock_runnable.invoke.call_count == 1
    assert exc_info.value.category == ErrorCategory.GEMINI_QUOTA_EXCEEDED
    assert "Gemini API quota exceeded" in exc_info.value.user_message


def test_langgraph_workflow_halts_on_solution_generation_failure(sample_problem):
    """Verify LangGraph halts after solution generation failure without C++ execution or reflection."""
    mock_generate_solutions = MagicMock(
        side_effect=SolutionGenerationError(
            category=ErrorCategory.GEMINI_QUOTA_EXCEEDED,
            user_message="Gemini API quota exceeded. Solution generation is temporarily unavailable.",
        )
    )
    mock_generate_tests = MagicMock()
    mock_evaluate = MagicMock()
    mock_analyze_failure = MagicMock()
    mock_reflect = MagicMock()

    deps = GraphDependencies(
        fetch_problem_fn=lambda pid: sample_problem,
        generate_solutions_fn=mock_generate_solutions,
        generate_tests_fn=mock_generate_tests,
        evaluate_fn=mock_evaluate,
        analyze_failure_fn=mock_analyze_failure,
        reflect_and_repair_fn=mock_reflect,
        max_repair_attempts=0,
    )

    workflow = create_leetforge_workflow(deps=deps)
    initial_state = create_initial_state(1)
    final_state = workflow.invoke(initial_state)

    # 1. State assertions
    assert final_state["status"] == "failed"
    assert final_state["failed_stage"] == "generate_solutions"
    assert final_state["error_category"] == ErrorCategory.GEMINI_QUOTA_EXCEEDED
    assert "Gemini API quota exceeded" in final_state["error"]

    # 2. Downstream stages must NOT have been called
    mock_generate_tests.assert_not_called()
    mock_evaluate.assert_not_called()
    mock_analyze_failure.assert_not_called()
    mock_reflect.assert_not_called()


@pytest.mark.anyio
async def test_job_manager_sse_lifecycle_on_gemini_429(sample_problem):
    """Verify FastAPI JobManager records correct failed stage, error category, and SSE events on 429."""
    manager = JobManager(max_concurrent_jobs=1, max_job_history=5, max_events_per_job=20)

    mock_generate_solutions = MagicMock(
        side_effect=SolutionGenerationError(
            category=ErrorCategory.GEMINI_QUOTA_EXCEEDED,
            user_message="Gemini API quota exceeded. Solution generation is temporarily unavailable.",
        )
    )

    deps = GraphDependencies(
        fetch_problem_fn=lambda pid: sample_problem,
        generate_solutions_fn=mock_generate_solutions,
        max_repair_attempts=0,
    )

    record = await manager.create_job(1, deps=deps)

    # Wait asynchronously for background lifecycle thread to terminate
    for _ in range(50):
        if record.status in ("completed", "failed"):
            break
        await asyncio.sleep(0.05)

    assert record.status == "failed"
    assert record.failed_stage == "generate_solutions"
    assert record.error_category == ErrorCategory.GEMINI_QUOTA_EXCEEDED
    assert "Gemini API quota exceeded" in (record.error or "")

    # Artifacts of failed and downstream stages must be None
    assert record.problem is not None
    assert record.solutions is None
    assert record.test_generation is None
    assert record.evaluation is None

    # Verify SSE events semantics
    event_names = [e.event for e in record.events]
    stages = [e.stage for e in record.events]

    assert "stage_completed" in event_names
    assert "fetch_problem" in stages
    assert "stage_failed" in event_names
    assert "generate_solutions" in stages
    assert "job_failed" in event_names

    # Check stage_failed event payload
    stage_failed_events = [e for e in record.events if e.event == "stage_failed"]
    assert len(stage_failed_events) >= 1
    assert stage_failed_events[0].stage == "generate_solutions"
    assert stage_failed_events[0].data["error_category"] == ErrorCategory.GEMINI_QUOTA_EXCEEDED
    assert stage_failed_events[0].data["failed_stage"] == "generate_solutions"

    # Verify SolveJobStatusResponse schema projection
    status_resp = record.to_status_response()
    assert status_resp.status == "failed"
    assert status_resp.failed_stage == "generate_solutions"
    assert status_resp.error_category == ErrorCategory.GEMINI_QUOTA_EXCEEDED
    assert "Gemini API quota exceeded" in (status_resp.error or "")
