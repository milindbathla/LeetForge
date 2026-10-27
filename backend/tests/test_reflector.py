"""Unit tests for the LangChain Reflection Agent."""

from unittest.mock import MagicMock, patch
import pytest

from app.agents.reflector import _format_diagnostic_details, _format_previous_attempts, reflect_and_repair
from app.leetcode.schemas import LeetCodeProblem
from app.models.reflection import FailureDiagnostic, FailureType, ReflectionResult, RepairAttempt


def _make_problem() -> LeetCodeProblem:
    return LeetCodeProblem(
        problem_id=1,
        slug="two-sum",
        title="Two Sum",
        difficulty="Easy",
        description="Given an array of integers nums and an integer target...",
        examples=[],
        constraints=["2 <= nums.length <= 10^4"],
        cpp_starter_code="class Solution {\npublic:\n    vector<int> twoSum(vector<int>& nums, int target) {\n        \n    }\n};",
    )


def test_format_diagnostic_details() -> None:
    """Verify that structured diagnostic fields format into clear bullet points."""
    diag = FailureDiagnostic(
        failure_type=FailureType.OFFICIAL_EXAMPLE_MISMATCH,
        candidate_type="optimized",
        test_case_id="tc_1",
        failing_input="nums = [2,7,11,15], target = 9",
        expected_output="[0,1]",
        actual_output="[-1,-1]",
        compiler_error=None,
    )
    details = _format_diagnostic_details(diag)
    assert "- Failing Test Input: nums = [2,7,11,15], target = 9" in details
    assert "- Expected Output: [0,1]" in details
    assert "- Actual Candidate Output: [-1,-1]" in details


def test_format_previous_attempts() -> None:
    """Verify that prior repair history is cleanly summarized."""
    attempt = RepairAttempt(
        attempt_number=1,
        candidate_type="optimized",
        failure_type=FailureType.COMPILATION_ERROR,
        original_code="class Solution {};",
        reflection_analysis="Syntax error near line 5",
        generation_status="success",
        evaluation_verdict="official_example_failed",
    )
    summary = _format_previous_attempts([attempt])
    assert "Attempt #1 (optimized)" in summary
    assert "Syntax error near line 5" in summary


@patch("app.agents.reflector.get_structured_llm")
def test_reflect_and_repair_success(mock_get_llm: MagicMock) -> None:
    """Verify successful reflection invocation and structured output parsing."""
    expected_result = ReflectionResult(
        root_cause_analysis="Wrong index returned when complement matched itself",
        proposed_fix="Ensure complement index != current index",
        corrected_code="class Solution {\npublic:\n    vector<int> twoSum() { return {0, 1}; }\n};",
        confidence="high",
    )

    mock_llm = MagicMock()
    mock_llm.invoke.return_value = expected_result
    mock_get_llm.return_value = mock_llm

    problem = _make_problem()
    diag = FailureDiagnostic(
        failure_type=FailureType.OFFICIAL_EXAMPLE_MISMATCH,
        candidate_type="optimized",
        failing_input="nums = [3,2,4], target = 6",
        expected_output="[1,2]",
        actual_output="[0,0]",
    )

    with patch("langchain_core.prompts.ChatPromptTemplate.__or__") as mock_or:
        mock_chain = MagicMock()
        mock_chain.invoke.return_value = expected_result
        mock_or.return_value = mock_chain

        res = reflect_and_repair(
            problem=problem,
            current_code="class Solution { ... };",
            candidate_type="optimized",
            diagnostic=diag,
        )

        assert res.root_cause_analysis == expected_result.root_cause_analysis
        assert "class Solution" in res.corrected_code


@patch("app.agents.reflector.get_structured_llm")
def test_reflect_and_repair_retries_and_fails(mock_get_llm: MagicMock) -> None:
    """Verify that reflection retries on exception and raises RuntimeError after max attempts."""
    mock_llm = MagicMock()
    mock_get_llm.return_value = mock_llm

    problem = _make_problem()
    diag = FailureDiagnostic(
        failure_type=FailureType.COMPILATION_ERROR,
        candidate_type="optimized",
        compiler_error="undefined symbol",
    )

    with patch("langchain_core.prompts.ChatPromptTemplate.__or__") as mock_or:
        mock_chain = MagicMock()
        mock_chain.invoke.side_effect = RuntimeError("Rate limited 429")
        mock_or.return_value = mock_chain

        with pytest.raises(RuntimeError, match="failed after 2 attempt"):
            reflect_and_repair(
                problem=problem,
                current_code="class Solution {};",
                candidate_type="optimized",
                diagnostic=diag,
                max_attempts=2,
            )
