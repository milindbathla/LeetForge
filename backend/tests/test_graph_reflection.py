"""Unit tests for LangGraph reflection and automated self-correction workflow."""

from unittest.mock import MagicMock
import pytest

from app.graph.nodes import GraphDependencies
from app.graph.workflow import create_leetforge_workflow
from app.leetcode.schemas import LeetCodeProblem
from app.models.evaluation import EvaluationSummary, VerificationVerdict
from app.models.reflection import FailureDiagnostic, FailureType, ReflectionResult
from app.models.solution import AlgorithmSolution, SolutionGenerationResult
from app.models.test_case import HarnessContract, TestCase, TestGenerationResult


def _make_problem() -> LeetCodeProblem:
    return LeetCodeProblem(
        problem_id=1,
        slug="two-sum",
        title="Two Sum",
        difficulty="Easy",
        description="Two Sum description",
        examples=[],
        constraints=["2 <= nums.length <= 10^4"],
        cpp_starter_code="class Solution {\npublic:\n    vector<int> twoSum(vector<int>& nums, int target) {}\n};",
    )


def _make_solutions(opt_code: str = "class Solution { /* initial */ };") -> SolutionGenerationResult:
    return SolutionGenerationResult(
        problem_id=1,
        title="Two Sum",
        slug="two-sum",
        brute_force=AlgorithmSolution(
            approach_name="Brute Force",
            explanation="Brute force",
            code="class Solution { /* brute */ };",
            time_complexity="O(n^2)",
            space_complexity="O(1)",
        ),
        optimized=AlgorithmSolution(
            approach_name="Optimized",
            explanation="Optimized",
            code=opt_code,
            time_complexity="O(n)",
            space_complexity="O(n)",
        ),
        starter_code_used="class Solution {\npublic:\n    vector<int> twoSum(vector<int>& nums, int target) {}\n};",
    )


def _make_test_generation() -> TestGenerationResult:
    tc = TestCase(
        id="tc_1",
        name="Example 1",
        category="official_example",
        source="official_example",
        expected_output_status="official",
        input_data="nums = [2,7,11,15], target = 9",
        expected_output="[0, 1]",
    )
    return TestGenerationResult(
        problem_id=1,
        test_cases=[tc],
        harness_contract=HarnessContract(
            problem_id=1,
            class_name="Solution",
            method_name="twoSum",
            argument_types=["vector<int>", "int"],
            return_type="vector<int>",
            is_supported_for_execution=True,
        ),
    )


def test_workflow_skips_reflection_when_evaluation_passes() -> None:
    """Verify that a passing evaluation routes directly to finalize without reflection."""
    eval_pass = EvaluationSummary(
        problem_id=1,
        total_test_cases=1,
        official_cases_evaluated=1,
        official_cases_passed=1,
        overall_verdict=VerificationVerdict.OFFICIAL_EXAMPLES_PASSED,
        confidence_assessment="All passed",
    )

    mock_reflect = MagicMock()
    deps = GraphDependencies(
        fetch_problem_fn=lambda pid: _make_problem(),
        generate_solutions_fn=lambda p, **kw: _make_solutions(),
        generate_tests_fn=lambda p, **kw: _make_test_generation(),
        evaluate_fn=lambda s, t: eval_pass,
        reflect_and_repair_fn=mock_reflect,
    )

    wf = create_leetforge_workflow(deps=deps)
    result = wf.invoke({"problem_id": 1})

    assert result["status"] == "completed"
    assert result["evaluation"].overall_verdict == VerificationVerdict.OFFICIAL_EXAMPLES_PASSED
    assert result["repair_attempts"] == 0
    mock_reflect.assert_not_called()


def test_workflow_triggers_reflection_and_heals() -> None:
    """Verify that a failing evaluation triggers reflection and achieves a passing verdict on re-evaluation."""
    eval_fail = EvaluationSummary(
        problem_id=1,
        total_test_cases=1,
        official_cases_evaluated=1,
        official_cases_passed=0,
        overall_verdict=VerificationVerdict.OFFICIAL_EXAMPLE_FAILED,
        confidence_assessment="Failed test 1",
    )
    eval_pass = EvaluationSummary(
        problem_id=1,
        total_test_cases=1,
        official_cases_evaluated=1,
        official_cases_passed=1,
        overall_verdict=VerificationVerdict.OFFICIAL_EXAMPLES_PASSED,
        confidence_assessment="All passed after fix",
    )

    eval_calls = 0

    def mock_eval(solutions, tests):
        nonlocal eval_calls
        eval_calls += 1
        if eval_calls == 1:
            return eval_fail
        return eval_pass

    mock_reflect = MagicMock(
        return_value=ReflectionResult(
            root_cause_analysis="Returned wrong indices",
            proposed_fix="Fix index mapping",
            corrected_code="class Solution { /* repaired */ };",
            confidence="high",
        )
    )

    deps = GraphDependencies(
        fetch_problem_fn=lambda pid: _make_problem(),
        generate_solutions_fn=lambda p, **kw: _make_solutions("class Solution { /* buggy */ };"),
        generate_tests_fn=lambda p, **kw: _make_test_generation(),
        evaluate_fn=mock_eval,
        reflect_and_repair_fn=mock_reflect,
        max_repair_attempts=2,
    )

    wf = create_leetforge_workflow(deps=deps)
    result = wf.invoke({"problem_id": 1})

    assert result["status"] == "completed"
    assert result["evaluation"].overall_verdict == VerificationVerdict.OFFICIAL_EXAMPLES_PASSED
    assert result["repair_attempts"] == 1
    assert len(result["repair_history"]) == 1
    assert result["repair_history"][0].is_improvement is True
    assert eval_calls == 2
    mock_reflect.assert_called_once()


def test_workflow_exhausts_repair_budget() -> None:
    """Verify that repeated failures terminate when the max repair attempt limit is reached."""
    eval_fail = EvaluationSummary(
        problem_id=1,
        total_test_cases=1,
        official_cases_evaluated=1,
        official_cases_passed=0,
        overall_verdict=VerificationVerdict.OFFICIAL_EXAMPLE_FAILED,
        confidence_assessment="Failed test 1",
    )

    attempt_count = 0

    def mock_reflect(*args, **kwargs):
        nonlocal attempt_count
        attempt_count += 1
        return ReflectionResult(
            root_cause_analysis="Attempting fix",
            proposed_fix="Try another logic",
            corrected_code=f"class Solution {{ /* attempt {attempt_count} */ }};",
            confidence="medium",
        )

    deps = GraphDependencies(
        fetch_problem_fn=lambda pid: _make_problem(),
        generate_solutions_fn=lambda p, **kw: _make_solutions(),
        generate_tests_fn=lambda p, **kw: _make_test_generation(),
        evaluate_fn=lambda s, t: eval_fail,
        reflect_and_repair_fn=mock_reflect,
        max_repair_attempts=2,
    )

    wf = create_leetforge_workflow(deps=deps)
    result = wf.invoke({"problem_id": 1, "max_repair_attempts": 2})

    assert result["status"] == "completed"
    assert result["repair_attempts"] == 2
    assert result["repair_status"] == "budget_exhausted"
    assert len(result["repair_history"]) == 2
    assert result["evaluation"].overall_verdict == VerificationVerdict.OFFICIAL_EXAMPLE_FAILED


def test_workflow_detects_identical_code_halts_loop() -> None:
    """Verify that identical code emitted by reflection halts the loop without infinite cycles."""
    eval_fail = EvaluationSummary(
        problem_id=1,
        total_test_cases=1,
        official_cases_evaluated=1,
        official_cases_passed=0,
        overall_verdict=VerificationVerdict.OFFICIAL_EXAMPLE_FAILED,
        confidence_assessment="Failed test 1",
    )

    initial_code = "class Solution { /* buggy */ };"
    mock_reflect = MagicMock(
        return_value=ReflectionResult(
            root_cause_analysis="Cannot find bug",
            proposed_fix="Return same code",
            corrected_code=initial_code,  # Exactly identical
            confidence="low",
        )
    )

    deps = GraphDependencies(
        fetch_problem_fn=lambda pid: _make_problem(),
        generate_solutions_fn=lambda p, **kw: _make_solutions(initial_code),
        generate_tests_fn=lambda p, **kw: _make_test_generation(),
        evaluate_fn=lambda s, t: eval_fail,
        reflect_and_repair_fn=mock_reflect,
        max_repair_attempts=3,
    )

    wf = create_leetforge_workflow(deps=deps)
    result = wf.invoke({"problem_id": 1})

    assert result["status"] == "completed"
    assert result["repair_attempts"] == 1
    assert result["repair_history"][0].generation_status == "identical_code"


def test_workflow_rollback_on_regression() -> None:
    """Verify that candidate code is rolled back if a repair causes a regression in passed tests."""
    initial_code = "class Solution { /* passes 2/3 */ };"
    eval_initial = EvaluationSummary(
        problem_id=1,
        total_test_cases=3,
        official_cases_evaluated=3,
        official_cases_passed=2,
        overall_verdict=VerificationVerdict.OFFICIAL_EXAMPLE_FAILED,
        confidence_assessment="Passed 2 of 3",
    )
    eval_regressed = EvaluationSummary(
        problem_id=1,
        total_test_cases=3,
        official_cases_evaluated=3,
        official_cases_passed=1,  # Regressed!
        overall_verdict=VerificationVerdict.OFFICIAL_EXAMPLE_FAILED,
        confidence_assessment="Passed 1 of 3",
    )

    eval_calls = 0

    def mock_eval(solutions, tests):
        nonlocal eval_calls
        eval_calls += 1
        if eval_calls == 1:
            return eval_initial
        return eval_regressed

    mock_reflect = MagicMock(
        return_value=ReflectionResult(
            root_cause_analysis="Attempted aggressive rewrite",
            proposed_fix="New approach",
            corrected_code="class Solution { /* regressed */ };",
            confidence="medium",
        )
    )

    deps = GraphDependencies(
        fetch_problem_fn=lambda pid: _make_problem(),
        generate_solutions_fn=lambda p, **kw: _make_solutions(initial_code),
        generate_tests_fn=lambda p, **kw: _make_test_generation(),
        evaluate_fn=mock_eval,
        reflect_and_repair_fn=mock_reflect,
        max_repair_attempts=1,
    )

    wf = create_leetforge_workflow(deps=deps)
    result = wf.invoke({"problem_id": 1, "max_repair_attempts": 1})

    assert len(result["repair_history"]) == 1
    assert result["repair_history"][0].is_regression is True
    # Verify rollback restored the initial code
    assert result["solutions"].optimized.code == initial_code
