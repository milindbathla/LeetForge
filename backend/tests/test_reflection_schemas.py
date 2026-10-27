"""Unit tests for Phase 6 reflection and repair Pydantic schemas."""

import pytest
from pydantic import ValidationError

from app.models.reflection import (
    FailureDiagnostic,
    FailureType,
    ReflectionResult,
    RepairAttempt,
    RepairHistory,
)


def test_failure_diagnostic_valid() -> None:
    """Verify that a valid FailureDiagnostic validates successfully."""
    diag = FailureDiagnostic(
        failure_type=FailureType.OFFICIAL_EXAMPLE_MISMATCH,
        candidate_type="optimized",
        test_case_id="tc_1",
        failing_input="nums = [2,7,11,15], target = 9",
        expected_output="[0,1]",
        actual_output="[-1,-1]",
        explanation="Official test failed",
        is_repairable=True,
    )
    assert diag.failure_type == FailureType.OFFICIAL_EXAMPLE_MISMATCH
    assert diag.candidate_type == "optimized"
    assert diag.is_repairable is True


def test_failure_diagnostic_invalid_candidate() -> None:
    """Verify that an invalid candidate identifier raises ValidationError."""
    with pytest.raises(ValidationError):
        FailureDiagnostic(
            failure_type=FailureType.COMPILATION_ERROR,
            candidate_type="invalid_target",  # type: ignore[arg-type]
        )


def test_reflection_result_valid() -> None:
    """Verify that a valid ReflectionResult strips markdown fences and validates class Solution."""
    res = ReflectionResult(
        root_cause_analysis="Off-by-one index error in hash map lookup",
        proposed_fix="Check presence before inserting into map",
        corrected_code="```cpp\nclass Solution {\npublic:\n    vector<int> twoSum() { return {}; }\n};\n```",
        confidence="high",
    )
    assert "```" not in res.corrected_code
    assert "class Solution" in res.corrected_code


def test_reflection_result_rejects_missing_class_solution() -> None:
    """Verify that code missing class Solution is rejected."""
    with pytest.raises(ValidationError, match="define 'class Solution'"):
        ReflectionResult(
            root_cause_analysis="Wrong syntax",
            proposed_fix="Rewrite function",
            corrected_code="int helper() { return 42; }",
            confidence="medium",
        )


def test_reflection_result_rejects_main_function() -> None:
    """Verify that code containing a main() function is rejected."""
    with pytest.raises(ValidationError, match=r"standalone 'main\(\)'"):
        ReflectionResult(
            root_cause_analysis="Syntax error",
            proposed_fix="Add main",
            corrected_code="class Solution {}; int main() { return 0; }",
            confidence="low",
        )


def test_repair_attempt_tracking() -> None:
    """Verify that RepairAttempt records iteration metadata cleanly."""
    attempt = RepairAttempt(
        attempt_number=1,
        candidate_type="optimized",
        failure_type=FailureType.COMPILATION_ERROR,
        original_code="class Solution { invalid syntax };",
        corrected_code="class Solution {};",
        reflection_analysis="Missing semicolon and bracket",
        generation_status="success",
        evaluation_verdict="official_examples_passed",
        official_cases_passed=3,
        official_cases_evaluated=3,
        is_improvement=True,
        is_regression=False,
    )
    assert attempt.attempt_number == 1
    assert attempt.is_improvement is True
    assert attempt.generation_status == "success"


def test_repair_history_model() -> None:
    """Verify that RepairHistory aggregates attempts and maintains status."""
    history = RepairHistory(
        total_attempts=2,
        successful_repairs=1,
        failed_repairs=1,
        budget_exhausted=False,
        best_candidate_code="class Solution {};",
        best_verdict="official_examples_passed",
    )
    assert history.total_attempts == 2
    assert history.successful_repairs == 1
    assert history.budget_exhausted is False
