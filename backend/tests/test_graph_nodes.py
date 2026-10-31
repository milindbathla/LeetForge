"""Unit tests for LangGraph node handlers and dependency injection (Test Group S)."""

from unittest.mock import MagicMock

import pytest

from app.graph.nodes import GraphDependencies, GraphNodes
from app.graph.state import create_initial_state
from app.leetcode.exceptions import ProblemNotFoundError
from app.leetcode.schemas import ProblemExample, LeetCodeProblem
from app.models.evaluation import EvaluationSummary, VerificationVerdict
from app.models.solution import AlgorithmSolution, SolutionGenerationResult
from app.models.test_case import ComparisonStrategy, HarnessContract, TestCase, TestGenerationResult


@pytest.fixture
def sample_problem() -> LeetCodeProblem:
    """Fixture providing a mock LeetCode problem."""
    return LeetCodeProblem(
        problem_id=1,
        title="Two Sum",
        slug="two-sum",
        difficulty="Easy",
        description_text="Two Sum problem",
        description_html="<p>Two Sum problem</p>",
        examples=[ProblemExample(example_number=1, input="[2,7], 9", output="[0,1]")],
        constraints=["2 <= nums.length <= 10^4"],
        cpp_starter_code="class Solution { public: vector<int> twoSum(vector<int>& nums, int target) {} };",
    )


@pytest.fixture
def sample_solutions() -> SolutionGenerationResult:
    """Fixture providing mock solution candidates."""
    return SolutionGenerationResult(
        problem_id=1,
        title="Two Sum",
        slug="two-sum",
        brute_force=AlgorithmSolution(
            approach_name="Nested Loops",
            explanation="Brute force O(n^2)",
            code="class Solution {};",
            time_complexity="O(n^2)",
            space_complexity="O(1)",
        ),
        optimized=AlgorithmSolution(
            approach_name="Hash Map",
            explanation="Hash table O(n)",
            code="class Solution {};",
            time_complexity="O(n)",
            space_complexity="O(n)",
        ),
        notes=["Test generation note"],
    )


@pytest.fixture
def sample_test_generation() -> TestGenerationResult:
    """Fixture providing mock test generation result."""
    return TestGenerationResult(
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
        notes=["AI Test Generation: UNAVAILABLE - Reason: Gemini 503"],
    )


def test_fetch_problem_success(sample_problem: LeetCodeProblem) -> None:
    """Verify fetch_problem node handles successful retrieval."""
    mock_fetch = MagicMock(return_value=sample_problem)
    nodes = GraphNodes(GraphDependencies(fetch_problem_fn=mock_fetch))

    state = create_initial_state(1)
    update = nodes.fetch_problem(state)

    assert update["current_stage"] == "fetch_problem"
    assert update["status"] == "running"
    assert update["problem"] == sample_problem
    assert update["error"] is None
    mock_fetch.assert_called_once_with(1)


def test_fetch_problem_invalid_id() -> None:
    """Verify fetch_problem rejects non-positive or non-integer problem IDs."""
    nodes = GraphNodes()

    state = create_initial_state(-1)
    update = nodes.fetch_problem(state)

    assert update["status"] == "failed"
    assert "Invalid problem ID" in update["error"]


def test_fetch_problem_retrieval_failure() -> None:
    """Verify fetch_problem gracefully captures retrieval exceptions."""
    mock_fetch = MagicMock(side_effect=ProblemNotFoundError("Problem #9999 not found."))
    nodes = GraphNodes(GraphDependencies(fetch_problem_fn=mock_fetch))

    state = create_initial_state(9999)
    update = nodes.fetch_problem(state)

    assert update["status"] == "failed"
    assert "Failed to retrieve LeetCode problem #9999" in update["error"]


def test_generate_solutions_success(sample_problem: LeetCodeProblem, sample_solutions: SolutionGenerationResult) -> None:
    """Verify generate_solutions stores candidates and extracts notes."""
    mock_gen = MagicMock(return_value=sample_solutions)
    nodes = GraphNodes(GraphDependencies(generate_solutions_fn=mock_gen))

    state = create_initial_state(1)
    state["problem"] = sample_problem
    update = nodes.generate_solutions(state)

    assert update["current_stage"] == "generate_solutions"
    assert update["status"] == "running"
    assert update["solutions"] == sample_solutions
    assert "Test generation note" in update["warnings"]


def test_generate_solutions_missing_problem() -> None:
    """Verify generate_solutions handles missing problem context."""
    nodes = GraphNodes()
    state = create_initial_state(1)
    update = nodes.generate_solutions(state)

    assert update["status"] == "failed"
    assert "problem data is missing" in update["error"]


def test_generate_solutions_failure(sample_problem: LeetCodeProblem) -> None:
    """Verify generate_solutions handles LLM API exceptions gracefully."""
    mock_gen = MagicMock(side_effect=Exception("503 UNAVAILABLE"))
    nodes = GraphNodes(GraphDependencies(generate_solutions_fn=mock_gen))

    state = create_initial_state(1)
    state["problem"] = sample_problem
    update = nodes.generate_solutions(state)

    assert update["status"] == "failed"
    assert "Solution generation failed" in update["error"]


def test_generate_tests_success(sample_problem: LeetCodeProblem, sample_test_generation: TestGenerationResult) -> None:
    """Verify generate_tests stores test suite and notes."""
    mock_gen_tests = MagicMock(return_value=sample_test_generation)
    nodes = GraphNodes(GraphDependencies(generate_tests_fn=mock_gen_tests))

    state = create_initial_state(1)
    state["problem"] = sample_problem
    update = nodes.generate_tests(state)

    assert update["current_stage"] == "generate_tests"
    assert update["status"] == "running"
    assert update["test_generation"] == sample_test_generation
    assert any("Gemini 503" in w for w in update["warnings"])


def test_evaluate_candidates_success(
    sample_solutions: SolutionGenerationResult,
    sample_test_generation: TestGenerationResult,
) -> None:
    """Verify evaluate_candidates invokes evaluator and stores report."""
    mock_eval_summary = EvaluationSummary(
        problem_id=1,
        total_test_cases=1,
        official_cases_evaluated=1,
        official_cases_passed=1,
        differential_cases_compared=1,
        differential_agreements=1,
        overall_verdict=VerificationVerdict.OFFICIAL_EXAMPLES_PASSED,
        confidence_assessment="All official examples passed.",
        notes=["All passed"],
    )
    mock_eval = MagicMock(return_value=mock_eval_summary)
    nodes = GraphNodes(GraphDependencies(evaluate_fn=mock_eval))

    state = create_initial_state(1)
    state["solutions"] = sample_solutions
    state["test_generation"] = sample_test_generation
    update = nodes.evaluate_candidates(state)

    assert update["current_stage"] == "evaluate_candidates"
    assert update["status"] == "running"
    assert update["evaluation"] == mock_eval_summary
    assert "All passed" in update["warnings"]


def test_finalize_result_completed() -> None:
    """Verify finalize_result produces completed status on successful evaluation."""
    nodes = GraphNodes()
    state = create_initial_state(1)
    state["evaluation"] = EvaluationSummary(
        problem_id=1,
        overall_verdict=VerificationVerdict.OFFICIAL_EXAMPLES_PASSED,
        confidence_assessment="Evaluation verified.",
    )
    update = nodes.finalize_result(state)

    assert update["current_stage"] == "finalize_result"
    assert update["status"] == "completed"
    assert update["error"] is None


def test_finalize_result_with_error() -> None:
    """Verify finalize_result marks workflow failed when error is recorded."""
    nodes = GraphNodes()
    state = create_initial_state(1)
    state["error"] = "Network error"
    update = nodes.finalize_result(state)

    assert update["status"] == "failed"
    assert update["error"] == "Network error"


def test_finalize_result_unsupported_contract() -> None:
    """Verify finalize_result marks status unsupported when contract cannot be executed."""
    nodes = GraphNodes()
    state = create_initial_state(146)
    state["test_generation"] = TestGenerationResult(
        problem_id=146,
        test_cases=[],
        total_cases=0,
        official_count=0,
        ai_generated_count=0,
        harness_contract=HarnessContract(
            problem_id=146,
            method_name="LRUCache",
            argument_types=["int"],
            return_type="int",
            is_supported_for_execution=False,
            unsupported_reason="Stateful design class deferred past MVP.",
        ),
    )
    update = nodes.finalize_result(state)

    assert update["status"] == "unsupported"
    assert any("Stateful design class" in w for w in update["warnings"])


def test_evaluate_candidates_execution_disabled(
    sample_solutions: SolutionGenerationResult,
    sample_test_generation: TestGenerationResult,
) -> None:
    """Verify evaluate_candidates returns NOT_PERFORMED verdict when enable_code_execution is False."""
    from app.config import Settings

    mock_eval = MagicMock()
    deps = GraphDependencies(
        evaluate_fn=mock_eval,
        settings=Settings(enable_code_execution=False),
    )
    nodes = GraphNodes(deps)

    state = create_initial_state(1)
    state["solutions"] = sample_solutions
    state["test_generation"] = sample_test_generation
    update = nodes.evaluate_candidates(state)

    # Evaluator must not be called
    mock_eval.assert_not_called()

    assert update["current_stage"] == "evaluate_candidates"
    assert update["status"] == "running"
    eval_summary = update["evaluation"]
    assert eval_summary.overall_verdict == VerificationVerdict.NOT_PERFORMED
    assert "disabled" in eval_summary.confidence_assessment.lower()
    assert any("disabled" in w.lower() for w in update["warnings"])


def test_finalize_result_not_performed() -> None:
    """Verify finalize_result marks workflow completed with execution warning when verdict is NOT_PERFORMED."""
    nodes = GraphNodes()
    state = create_initial_state(1)
    state["evaluation"] = EvaluationSummary(
        problem_id=1,
        overall_verdict=VerificationVerdict.NOT_PERFORMED,
        confidence_assessment="Code execution disabled.",
    )
    update = nodes.finalize_result(state)

    assert update["current_stage"] == "finalize_result"
    assert update["status"] == "completed"
    assert update["error"] is None
    assert any("code execution is disabled" in w.lower() for w in update["warnings"])


def test_generate_tests_zero_ai_cases_when_execution_disabled(
    sample_problem: LeetCodeProblem,
    sample_test_generation: TestGenerationResult,
) -> None:
    """The generation-only path requests no extra AI test cases."""
    from app.config import Settings

    mock_gen_tests = MagicMock(return_value=sample_test_generation)
    settings = Settings(enable_code_execution=False, _env_file=None)
    nodes = GraphNodes(GraphDependencies(
        generate_tests_fn=mock_gen_tests, settings=settings,
    ))
    state = create_initial_state(1)
    state["problem"] = sample_problem

    update = nodes.generate_tests(state)

    assert update["status"] == "running"
    assert update["test_generation"] is sample_test_generation
    mock_gen_tests.assert_called_once_with(sample_problem, count=0, settings=settings)


def test_generate_tests_keeps_ai_cases_when_execution_enabled(
    sample_problem: LeetCodeProblem,
    sample_test_generation: TestGenerationResult,
) -> None:
    """Execution-enabled jobs retain the full test synthesis path."""
    from app.config import Settings

    mock_gen_tests = MagicMock(return_value=sample_test_generation)
    settings = Settings(enable_code_execution=True, _env_file=None)
    nodes = GraphNodes(GraphDependencies(
        generate_tests_fn=mock_gen_tests, settings=settings,
    ))
    state = create_initial_state(1)
    state["problem"] = sample_problem

    nodes.generate_tests(state)

    mock_gen_tests.assert_called_once_with(sample_problem, count=8, settings=settings)
