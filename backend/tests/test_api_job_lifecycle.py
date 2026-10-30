"""Integration tests for JobManager asynchronous workflow lifecycle execution."""

import asyncio
import pytest

from app.api.jobs import JobManager
from app.graph.nodes import GraphDependencies
from app.leetcode.schemas import LeetCodeProblem
from app.models.evaluation import EvaluationSummary, TestCaseEvaluation, VerificationVerdict
from app.models.solution import AlgorithmSolution, SolutionGenerationResult
from app.models.test_case import ComparisonStrategy, HarnessContract, TestCase, TestGenerationResult


def _mock_problem(problem_id: int = 1) -> LeetCodeProblem:
    return LeetCodeProblem(
        problem_id=problem_id,
        slug="two-sum",
        title="Two Sum",
        difficulty="Easy",
        content="Two sum description...",
        constraints=["1 <= nums.length <= 100"],
        examples=[],
        cpp_starter_code="class Solution {\npublic:\n    vector<int> twoSum(vector<int>& nums, int target) {\n        return {};\n    }\n};",
    )


def _mock_solutions(problem, *args, **kwargs) -> SolutionGenerationResult:
    return SolutionGenerationResult(
        problem_id=problem.problem_id,
        title=problem.title,
        slug=problem.slug,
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
        starter_code_used=problem.cpp_starter_code,
    )


def _mock_tests(problem, *args, **kwargs) -> TestGenerationResult:
    case = TestCase(
        id="case_1",
        name="Official example 1",
        category="official_example",
        input_data="[2, 7, 11, 15], 9",
        expected_output="[0, 1]",
        expected_output_status="official",
        source="official_example",
    )
    contract = HarnessContract(
        problem_id=1,
        method_name="twoSum",
        return_type="vector<int>",
        comparison_strategy=ComparisonStrategy.EXACT_MATCH,
        is_supported_for_execution=True,
    )
    return TestGenerationResult(
        problem_id=problem.problem_id,
        test_cases=[case],
        harness_contract=contract,
    )


def _mock_evaluation(*args, **kwargs) -> EvaluationSummary:
    case_eval = TestCaseEvaluation(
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
    return EvaluationSummary(
        problem_id=1,
        overall_verdict=VerificationVerdict.OFFICIAL_EXAMPLES_PASSED,
        confidence_assessment="All official test examples passed successfully.",
        official_cases_evaluated=1,
        official_cases_passed=1,
        case_evaluations=[case_eval],
        differential_agreements=1,
        differential_mismatches=0,
    )


def test_job_manager_lifecycle_completes_successfully() -> None:
    """Verify that JobManager executes the LangGraph workflow in the background and populates job state."""

    async def _run():
        manager = JobManager()
        deps = GraphDependencies(
            fetch_problem_fn=lambda pid, **kwargs: _mock_problem(pid),
            generate_solutions_fn=_mock_solutions,
            generate_tests_fn=_mock_tests,
            evaluate_fn=_mock_evaluation,
        )

        record = await manager.create_job(problem_id=1, max_repairs=3, deps=deps)
        assert record.status in ("pending", "running", "completed")

        # Await background completion (should take < 1 second with mocks)
        for _ in range(50):
            if record.status not in ("pending", "running"):
                break
            await asyncio.sleep(0.05)

        assert record.status == "completed"
        assert record.problem is not None
        assert record.problem.title == "Two Sum"
        assert record.solutions is not None
        assert record.solutions.optimized.approach_name == "Hash Map"
        assert record.evaluation is not None
        assert record.evaluation.overall_verdict == VerificationVerdict.OFFICIAL_EXAMPLES_PASSED
        assert len(record.events) >= 5

        # Check event order
        stages = [e.stage for e in record.events]
        assert "fetch_problem" in stages
        assert "generate_solutions" in stages
        assert "generate_tests" in stages
        assert "evaluate_candidates" in stages
        assert "finalize_result" in stages

    asyncio.run(_run())


def test_job_manager_event_streaming_generator() -> None:
    """Verify that subscribe_events delivers all stage events and terminates cleanly."""

    async def _run():
        manager = JobManager()
        deps = GraphDependencies(
            fetch_problem_fn=lambda pid, **kwargs: _mock_problem(pid),
            generate_solutions_fn=_mock_solutions,
            generate_tests_fn=_mock_tests,
            evaluate_fn=_mock_evaluation,
        )

        record = await manager.create_job(problem_id=1, max_repairs=3, deps=deps)

        collected_events = []
        async for event in manager.subscribe_events(record.job_id):
            collected_events.append(event)

        assert len(collected_events) >= 5
        assert collected_events[-1].event in ("job_completed", "job_failed")
        assert collected_events[-1].stage == "finalize_result"

    asyncio.run(_run())


def test_job_manager_lifecycle_code_execution_disabled() -> None:
    """Verify that when code execution is disabled, solutions are generated and evaluation verdict is not_performed."""
    from app.config import Settings

    async def _run():
        manager = JobManager()
        deps = GraphDependencies(
            fetch_problem_fn=lambda pid, **kwargs: _mock_problem(pid),
            generate_solutions_fn=_mock_solutions,
            generate_tests_fn=_mock_tests,
            # Even if evaluate_fn is provided, execution is disabled via settings
            evaluate_fn=_mock_evaluation,
            settings=Settings(enable_code_execution=False),
        )

        record = await manager.create_job(problem_id=1, max_repairs=3, deps=deps)
        assert record.status in ("pending", "running", "completed")

        for _ in range(50):
            if record.status not in ("pending", "running"):
                break
            await asyncio.sleep(0.05)

        assert record.status == "completed"
        assert record.solutions is not None
        assert record.solutions.brute_force.approach_name == "Brute Force"
        assert record.solutions.optimized.approach_name == "Hash Map"
        assert record.evaluation is not None
        assert record.evaluation.overall_verdict == VerificationVerdict.NOT_PERFORMED
        assert "disabled" in record.evaluation.confidence_assessment.lower()
        assert any("disabled" in w.lower() for w in record.warnings)

    asyncio.run(_run())
