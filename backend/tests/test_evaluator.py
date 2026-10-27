"""Unit tests for the differential evaluator using mocked compilation and runner."""

from unittest.mock import patch

from app.execution.evaluator import evaluate_problem_solutions
from app.models.evaluation import VerificationVerdict
from app.models.execution import CompilationResult, ExecutionResult, ExecutionStatus
from app.models.solution import AlgorithmSolution, SolutionGenerationResult
from app.models.test_case import ComparisonStrategy, HarnessContract, TestCase, TestGenerationResult


def _make_dummy_solution_result() -> SolutionGenerationResult:
    return SolutionGenerationResult(
        problem_id=1,
        title="Two Sum",
        slug="two-sum",
        brute_force=AlgorithmSolution(
            approach_name="Nested Loops",
            explanation="Brute force O(n^2)",
            code="class Solution { public: vector<int> twoSum(vector<int>& nums, int target) { return {0, 1}; } };",
            time_complexity="O(n^2)",
            space_complexity="O(1)",
        ),
        optimized=AlgorithmSolution(
            approach_name="Hash Map",
            explanation="Hash map O(n)",
            code="class Solution { public: vector<int> twoSum(vector<int>& nums, int target) { return {0, 1}; } };",
            time_complexity="O(n)",
            space_complexity="O(n)",
        ),
    )


def _make_dummy_test_result() -> TestGenerationResult:
    contract = HarnessContract(
        problem_id=1,
        method_name="twoSum",
        argument_types=["vector<int>&", "int"],
        return_type="vector<int>",
        comparison_strategy=ComparisonStrategy.ORDER_INSENSITIVE_ARRAY,
    )
    tests = [
        TestCase(
            id="official-1",
            name="Example 1",
            category="official_example",
            input_data="nums = [2,7,11,15], target = 9",
            expected_output="[0, 1]",
            expected_output_status="official",
            source="official_example",
        ),
        TestCase(
            id="ai-1",
            name="Duplicates Case",
            category="edge_case",
            input_data="nums = [3,3], target = 6",
            expected_output="[0, 1]",
            expected_output_status="unverified",
            source="ai_generated",
        ),
    ]
    return TestGenerationResult(
        problem_id=1,
        test_cases=tests,
        total_cases=len(tests),
        official_count=1,
        ai_generated_count=1,
        harness_contract=contract,
    )


def test_evaluator_unsupported_problem() -> None:
    """Verify unsupported problem contract immediately yields UNSUPPORTED verdict."""
    sol_res = _make_dummy_solution_result()
    test_res = _make_dummy_test_result()
    assert test_res.harness_contract is not None
    test_res.harness_contract.is_supported_for_execution = False
    test_res.harness_contract.unsupported_reason = "Complex stateful design problem."

    eval_summary = evaluate_problem_solutions(sol_res, test_res)
    assert eval_summary.overall_verdict == VerificationVerdict.UNSUPPORTED
    assert "unsupported" in eval_summary.confidence_assessment.lower()


def test_evaluator_compilation_failure() -> None:
    """Verify optimized candidate compilation failure returns COMPILATION_ERROR."""
    sol_res = _make_dummy_solution_result()
    test_res = _make_dummy_test_result()

    failed_comp = CompilationResult(
        success=False,
        return_code=1,
        stderr="error: undefined reference",
        error_message="Compilation failed with exit code 1.",
    )

    with patch("app.execution.evaluator.compile_cpp_source", return_value=failed_comp):
        eval_summary = evaluate_problem_solutions(sol_res, test_res)
        assert eval_summary.overall_verdict == VerificationVerdict.COMPILATION_ERROR
        assert eval_summary.compilation_errors >= 1
        assert "failed compilation" in eval_summary.confidence_assessment.lower()


def test_evaluator_all_official_and_differential_pass() -> None:
    """Verify all official examples passing and differential agreement yields OFFICIAL_EXAMPLES_PASSED."""
    sol_res = _make_dummy_solution_result()
    test_res = _make_dummy_test_result()

    ok_comp = CompilationResult(success=True, return_code=0, binary_path="/fake/binary.exe")
    ok_exec = ExecutionResult(
        test_case_id="tc-1",
        status=ExecutionStatus.SUCCESS,
        parsed_output=[0, 1],
    )

    with patch("app.execution.evaluator.compile_cpp_source", return_value=ok_comp):
        with patch("app.execution.evaluator.execute_binary", return_value=ok_exec):
            eval_summary = evaluate_problem_solutions(sol_res, test_res)
            assert eval_summary.overall_verdict == VerificationVerdict.OFFICIAL_EXAMPLES_PASSED
            assert eval_summary.official_cases_evaluated == 1
            assert eval_summary.official_cases_passed == 1
            assert eval_summary.differential_agreements == 2
            assert eval_summary.differential_mismatches == 0


def test_evaluator_official_example_fails() -> None:
    """Verify candidate producing incorrect answer on official example returns OFFICIAL_EXAMPLE_FAILED."""
    sol_res = _make_dummy_solution_result()
    test_res = _make_dummy_test_result()

    ok_comp = CompilationResult(success=True, return_code=0, binary_path="/fake/binary.exe")
    wrong_exec = ExecutionResult(
        test_case_id="official-1",
        status=ExecutionStatus.SUCCESS,
        parsed_output=[99, 99],  # Wrong answer!
    )

    with patch("app.execution.evaluator.compile_cpp_source", return_value=ok_comp):
        with patch("app.execution.evaluator.execute_binary", return_value=wrong_exec):
            eval_summary = evaluate_problem_solutions(sol_res, test_res)
            assert eval_summary.overall_verdict == VerificationVerdict.OFFICIAL_EXAMPLE_FAILED
            assert eval_summary.official_cases_passed == 0


def test_evaluator_differential_mismatch() -> None:
    """Verify baseline and optimized disagreeing yields DIFFERENTIAL_MISMATCH."""
    sol_res = _make_dummy_solution_result()
    test_res = _make_dummy_test_result()

    def mock_compile(binary_name: str = "binary", **kwargs: object) -> CompilationResult:
        return CompilationResult(success=True, return_code=0, binary_path=f"/fake/{binary_name}.exe")

    def mock_exec(binary_path: str, **kwargs: object) -> ExecutionResult:
        if "baseline" in binary_path:
            return ExecutionResult(test_case_id="tc", status=ExecutionStatus.SUCCESS, parsed_output=[0, 1])
        # Optimized returns different output
        return ExecutionResult(test_case_id="tc", status=ExecutionStatus.SUCCESS, parsed_output=[1, 2])

    with patch("app.execution.evaluator.compile_cpp_source", side_effect=mock_compile):
        with patch("app.execution.evaluator.execute_binary", side_effect=mock_exec):
            eval_summary = evaluate_problem_solutions(sol_res, test_res)
            assert eval_summary.overall_verdict in (
                VerificationVerdict.OFFICIAL_EXAMPLE_FAILED,
                VerificationVerdict.DIFFERENTIAL_MISMATCH,
            )
            assert eval_summary.differential_mismatches >= 1

