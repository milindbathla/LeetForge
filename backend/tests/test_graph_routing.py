"""Unit tests for LangGraph conditional routing decisions (Test Group T)."""

from app.graph.routing import (
    route_after_evaluation,
    route_after_fetch,
    route_after_solutions,
    route_after_tests,
)
from app.graph.state import create_initial_state
from app.leetcode.schemas import ProblemExample, LeetCodeProblem
from app.models.evaluation import EvaluationSummary, VerificationVerdict
from app.models.solution import AlgorithmSolution, SolutionGenerationResult
from app.models.test_case import HarnessContract, TestCase, TestGenerationResult


def test_route_after_fetch_success() -> None:
    """Verify route_after_fetch directs to generate_solutions on success."""
    state = create_initial_state(1)
    state["problem"] = LeetCodeProblem(
        problem_id=1,
        title="Two Sum",
        slug="two-sum",
        difficulty="Easy",
        description_text="Two sum",
        description_html="<p>Two sum</p>",
        examples=[],
        constraints=[],
        cpp_starter_code="class Solution {};",
    )
    assert route_after_fetch(state) == "generate_solutions"


def test_route_after_fetch_failure() -> None:
    """Verify route_after_fetch directs to finalize_result on failure."""
    state = create_initial_state(1)
    state["error"] = "Retrieval failed."
    assert route_after_fetch(state) == "finalize_result"

    state_no_error_no_problem = create_initial_state(1)
    assert route_after_fetch(state_no_error_no_problem) == "finalize_result"


def test_route_after_solutions_success() -> None:
    """Verify route_after_solutions directs to generate_tests on success."""
    state = create_initial_state(1)
    state["solutions"] = SolutionGenerationResult(
        problem_id=1,
        title="Two Sum",
        slug="two-sum",
        brute_force=AlgorithmSolution(
            approach_name="Nested Loops",
            explanation="O(n^2)",
            code="class Solution {};",
            time_complexity="O(n^2)",
            space_complexity="O(1)",
        ),
        optimized=AlgorithmSolution(
            approach_name="Hash Map",
            explanation="O(n)",
            code="class Solution {};",
            time_complexity="O(n)",
            space_complexity="O(n)",
        ),
    )
    assert route_after_solutions(state) == "generate_tests"


def test_route_after_solutions_failure() -> None:
    """Verify route_after_solutions directs to finalize_result on failure."""
    state = create_initial_state(1)
    state["error"] = "Solution generation failed."
    assert route_after_solutions(state) == "finalize_result"

    state_no_sol = create_initial_state(1)
    assert route_after_solutions(state_no_sol) == "finalize_result"


def test_route_after_tests_success() -> None:
    """Verify route_after_tests directs to evaluate_candidates when executable tests exist."""
    state = create_initial_state(1)
    state["test_generation"] = TestGenerationResult(
        problem_id=1,
        test_cases=[
            TestCase(
                id="tc-1",
                name="Example 1",
                category="official_example",
                input_data="[2,7], 9",
                expected_output="[0,1]",
                expected_output_status="official",
                source="official_example",
            )
        ],
        total_cases=1,
        official_count=1,
        ai_generated_count=0,
        harness_contract=HarnessContract(
            problem_id=1,
            method_name="twoSum",
            argument_types=["vector<int>&", "int"],
            return_type="vector<int>",
            is_supported_for_execution=True,
        ),
    )
    assert route_after_tests(state) == "evaluate_candidates"


def test_route_after_tests_zero_cases() -> None:
    """Verify route_after_tests routes to finalize_result if test suite is empty."""
    state = create_initial_state(1)
    state["test_generation"] = TestGenerationResult(
        problem_id=1,
        test_cases=[],
        total_cases=0,
        official_count=0,
        ai_generated_count=0,
        harness_contract=HarnessContract(
            problem_id=1,
            method_name="twoSum",
            argument_types=["vector<int>&", "int"],
            return_type="vector<int>",
            is_supported_for_execution=True,
        ),
    )
    assert route_after_tests(state) == "finalize_result"


def test_route_after_tests_unsupported_contract() -> None:
    """Verify route_after_tests routes to finalize_result when contract is unsupported."""
    state = create_initial_state(146)
    state["test_generation"] = TestGenerationResult(
        problem_id=146,
        test_cases=[
            TestCase(
                id="tc-1",
                name="Example 1",
                category="official_example",
                input_data="[2]",
                expected_output="null",
                expected_output_status="official",
                source="official_example",
            )
        ],
        total_cases=1,
        official_count=1,
        ai_generated_count=0,
        harness_contract=HarnessContract(
            problem_id=146,
            method_name="LRUCache",
            argument_types=["int"],
            return_type="void",
            is_supported_for_execution=False,
            unsupported_reason="Stateful class problem.",
        ),
    )
    assert route_after_tests(state) == "finalize_result"


def test_route_after_evaluation_not_performed() -> None:
    """Verify route_after_evaluation routes directly to finalize_result when verdict is NOT_PERFORMED."""
    state = create_initial_state(1)
    state["evaluation"] = EvaluationSummary(
        problem_id=1,
        overall_verdict=VerificationVerdict.NOT_PERFORMED,
        confidence_assessment="Code execution is disabled on the server.",
    )
    assert route_after_evaluation(state) == "finalize_result"


def test_route_after_evaluation_proceeds_to_failure_analysis() -> None:
    """Verify route_after_evaluation routes to analyze_failure when verdict indicates test failures."""
    state = create_initial_state(1)
    state["evaluation"] = EvaluationSummary(
        problem_id=1,
        overall_verdict=VerificationVerdict.OFFICIAL_EXAMPLE_FAILED,
        confidence_assessment="Official test mismatch.",
    )
    assert route_after_evaluation(state) == "analyze_failure"
