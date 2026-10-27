"""Workflow execution, checkpointing, and streaming tests for LeetForge LangGraph (Test Group U)."""

from unittest.mock import MagicMock

from langgraph.checkpoint.memory import MemorySaver

from app.graph.state import create_initial_state
from app.graph.workflow import create_leetforge_workflow, solve_problem
from app.leetcode.schemas import ProblemExample, LeetCodeProblem
from app.models.evaluation import EvaluationSummary, VerificationVerdict
from app.models.solution import AlgorithmSolution, SolutionGenerationResult
from app.models.test_case import HarnessContract, TestCase, TestGenerationResult


def _make_mock_problem(problem_id: int = 1) -> LeetCodeProblem:
    return LeetCodeProblem(
        problem_id=problem_id,
        title="Two Sum",
        slug="two-sum",
        difficulty="Easy",
        description_text="Two sum description",
        description_html="<p>Two sum description</p>",
        examples=[ProblemExample(example_number=1, input="[2,7], 9", output="[0,1]")],
        constraints=["2 <= nums.length <= 10^4"],
        cpp_starter_code="class Solution { public: vector<int> twoSum(vector<int>& nums, int target) {} };",
    )


def _make_mock_solutions(problem_id: int = 1) -> SolutionGenerationResult:
    return SolutionGenerationResult(
        problem_id=problem_id,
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


def _make_mock_tests(problem_id: int = 1, supported: bool = True) -> TestGenerationResult:
    return TestGenerationResult(
        problem_id=problem_id,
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
            problem_id=problem_id,
            method_name="twoSum",
            argument_types=["vector<int>&", "int"],
            return_type="vector<int>",
            is_supported_for_execution=supported,
            unsupported_reason="Unsupported type" if not supported else None,
        ),
    )


def _make_mock_evaluation(problem_id: int = 1) -> EvaluationSummary:
    return EvaluationSummary(
        problem_id=problem_id,
        total_test_cases=1,
        official_cases_evaluated=1,
        official_cases_passed=1,
        differential_cases_compared=1,
        differential_agreements=1,
        overall_verdict=VerificationVerdict.OFFICIAL_EXAMPLES_PASSED,
        confidence_assessment="Evaluation passed successfully.",
        notes=["Evaluation passed."],
    )


def test_workflow_full_success_path() -> None:
    """Verify that a successful workflow executes all nodes once and completes."""
    mock_fetch = MagicMock(return_value=_make_mock_problem(1))
    mock_sols = MagicMock(return_value=_make_mock_solutions(1))
    mock_tests = MagicMock(return_value=_make_mock_tests(1))
    mock_eval = MagicMock(return_value=_make_mock_evaluation(1))

    workflow = create_leetforge_workflow(
        fetch_problem_fn=mock_fetch,
        generate_solutions_fn=mock_sols,
        generate_tests_fn=mock_tests,
        evaluate_fn=mock_eval,
    )

    initial_state = create_initial_state(1)
    final_state = workflow.invoke(initial_state)

    assert final_state["status"] == "completed"
    assert final_state["current_stage"] == "finalize_result"
    assert final_state["error"] is None
    assert final_state["evaluation"].overall_verdict == VerificationVerdict.OFFICIAL_EXAMPLES_PASSED

    # Assert single execution of each node
    mock_fetch.assert_called_once_with(1)
    mock_sols.assert_called_once()
    mock_tests.assert_called_once()
    mock_eval.assert_called_once()


def test_workflow_retrieval_failure_short_circuits() -> None:
    """Verify that fetch failure routes directly to finalize_result without invoking downstream nodes."""
    mock_fetch = MagicMock(side_effect=Exception("LeetCode API unavailable"))
    mock_sols = MagicMock()
    mock_tests = MagicMock()
    mock_eval = MagicMock()

    workflow = create_leetforge_workflow(
        fetch_problem_fn=mock_fetch,
        generate_solutions_fn=mock_sols,
        generate_tests_fn=mock_tests,
        evaluate_fn=mock_eval,
    )

    final_state = workflow.invoke(create_initial_state(999))

    assert final_state["status"] == "failed"
    assert "LeetCode API unavailable" in final_state["error"]
    assert final_state["current_stage"] == "finalize_result"

    mock_fetch.assert_called_once()
    mock_sols.assert_not_called()
    mock_tests.assert_not_called()
    mock_eval.assert_not_called()


def test_workflow_solution_generation_failure_short_circuits() -> None:
    """Verify that solution generation failure routes directly to finalize_result."""
    mock_fetch = MagicMock(return_value=_make_mock_problem(1))
    mock_sols = MagicMock(side_effect=Exception("Gemini quota exceeded"))
    mock_tests = MagicMock()
    mock_eval = MagicMock()

    workflow = create_leetforge_workflow(
        fetch_problem_fn=mock_fetch,
        generate_solutions_fn=mock_sols,
        generate_tests_fn=mock_tests,
        evaluate_fn=mock_eval,
    )

    final_state = workflow.invoke(create_initial_state(1))

    assert final_state["status"] == "failed"
    assert "Gemini quota exceeded" in final_state["error"]

    mock_fetch.assert_called_once()
    mock_sols.assert_called_once()
    mock_tests.assert_not_called()
    mock_eval.assert_not_called()


def test_workflow_unsupported_contract_routes_to_finalize() -> None:
    """Verify that unsupported execution contract routes to finalize_result without evaluation."""
    mock_fetch = MagicMock(return_value=_make_mock_problem(146))
    mock_sols = MagicMock(return_value=_make_mock_solutions(146))
    mock_tests = MagicMock(return_value=_make_mock_tests(146, supported=False))
    mock_eval = MagicMock()

    workflow = create_leetforge_workflow(
        fetch_problem_fn=mock_fetch,
        generate_solutions_fn=mock_sols,
        generate_tests_fn=mock_tests,
        evaluate_fn=mock_eval,
    )

    final_state = workflow.invoke(create_initial_state(146))

    assert final_state["status"] == "unsupported"
    assert final_state["current_stage"] == "finalize_result"

    mock_tests.assert_called_once()
    mock_eval.assert_not_called()


def test_workflow_checkpointing_in_memory() -> None:
    """Verify in-memory checkpointing saves state and isolates separate thread IDs."""
    checkpointer = MemorySaver()
    workflow = create_leetforge_workflow(
        fetch_problem_fn=lambda pid: _make_mock_problem(pid),
        generate_solutions_fn=lambda prob, **kw: _make_mock_solutions(prob.problem_id),
        generate_tests_fn=lambda prob, **kw: _make_mock_tests(prob.problem_id),
        evaluate_fn=lambda sols, tests, **kw: _make_mock_evaluation(sols.problem_id),
        checkpointer=checkpointer,
    )

    config_1 = {"configurable": {"thread_id": "thread-problem-1"}}
    state_1 = workflow.invoke(create_initial_state(1), config=config_1)
    assert state_1["status"] == "completed"
    assert state_1["problem_id"] == 1

    config_2 = {"configurable": {"thread_id": "thread-problem-2"}}
    state_2 = workflow.invoke(create_initial_state(20), config=config_2)
    assert state_2["status"] == "completed"
    assert state_2["problem_id"] == 20

    # Retrieve saved checkpoints
    saved_state_1 = workflow.get_state(config_1)
    assert saved_state_1.values["problem_id"] == 1

    saved_state_2 = workflow.get_state(config_2)
    assert saved_state_2.values["problem_id"] == 20


def test_workflow_streaming_updates() -> None:
    """Verify that workflow.stream emits node updates in stage order without duplicate execution."""
    call_counts = {"fetch": 0, "sols": 0, "tests": 0, "eval": 0}

    def _fetch(pid):
        call_counts["fetch"] += 1
        return _make_mock_problem(pid)

    def _sols(prob, **kw):
        call_counts["sols"] += 1
        return _make_mock_solutions(prob.problem_id)

    def _tests(prob, **kw):
        call_counts["tests"] += 1
        return _make_mock_tests(prob.problem_id)

    def _eval(sols, tests, **kw):
        call_counts["eval"] += 1
        return _make_mock_evaluation(sols.problem_id)

    workflow = create_leetforge_workflow(
        fetch_problem_fn=_fetch,
        generate_solutions_fn=_sols,
        generate_tests_fn=_tests,
        evaluate_fn=_eval,
    )

    initial_state = create_initial_state(1)
    stages_emitted: list[str] = []

    for chunk in workflow.stream(initial_state, stream_mode="updates"):
        for node_name in chunk.keys():
            stages_emitted.append(node_name)

    expected_stages = [
        "fetch_problem",
        "generate_solutions",
        "generate_tests",
        "evaluate_candidates",
        "analyze_failure",
        "finalize_result",
    ]
    assert stages_emitted == expected_stages

    # Verify each node executed exactly once
    assert call_counts["fetch"] == 1
    assert call_counts["sols"] == 1
    assert call_counts["tests"] == 1
    assert call_counts["eval"] == 1


def test_solve_problem_convenience_helper() -> None:
    """Verify solve_problem helper executes workflow end to end."""
    res = solve_problem(
        1,
        fetch_problem_fn=lambda pid: _make_mock_problem(pid),
        generate_solutions_fn=lambda prob, **kw: _make_mock_solutions(prob.problem_id),
        generate_tests_fn=lambda prob, **kw: _make_mock_tests(prob.problem_id),
        evaluate_fn=lambda sols, tests, **kw: _make_mock_evaluation(sols.problem_id),
    )
    assert res["status"] == "completed"
    assert res["evaluation"] is not None
