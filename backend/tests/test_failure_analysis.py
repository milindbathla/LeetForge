"""Unit tests for deterministic failure analysis and diagnostics."""

from app.agents.failure_analyzer import analyze_evaluation_failure, sanitize_diagnostic_text
from app.models.evaluation import EvaluationSummary, TestCaseEvaluation, VerificationVerdict
from app.models.execution import (
    CandidateExecutionReport,
    CompilationResult,
    ExecutionResult,
    ExecutionStatus,
)
from app.models.reflection import FailureType
from app.models.test_case import TestCase, TestGenerationResult


def _make_eval_summary(
    overall_verdict: VerificationVerdict,
    opt_comp_success: bool = True,
    base_comp_success: bool = True,
    case_evals: list[TestCaseEvaluation] | None = None,
    notes: list[str] | None = None,
) -> EvaluationSummary:
    opt_comp = CompilationResult(
        success=opt_comp_success,
        return_code=0 if opt_comp_success else 1,
        stderr="" if opt_comp_success else "error: expected ';' before '}' in E:\\dev\\source.cpp",
    )
    base_comp = CompilationResult(
        success=base_comp_success,
        return_code=0 if base_comp_success else 1,
        stderr="" if base_comp_success else "error: undefined symbol",
    )
    return EvaluationSummary(
        problem_id=1,
        total_test_cases=len(case_evals or []),
        overall_verdict=overall_verdict,
        confidence_assessment="Test evaluation",
        optimized_report=CandidateExecutionReport(
            candidate_type="optimized",
            compilation=opt_comp,
            overall_status="compiled" if opt_comp_success else "compilation_failed",
        ),
        baseline_report=CandidateExecutionReport(
            candidate_type="brute_force",
            compilation=base_comp,
            overall_status="compiled" if base_comp_success else "compilation_failed",
        ),
        case_evaluations=case_evals or [],
        notes=notes or [],
    )


def test_sanitize_diagnostic_text() -> None:
    """Verify that file paths are redacted and string length capped."""
    raw = "error at C:\\Users\\secret_user\\code\\test.cpp:12:3: invalid token"
    sanitized = sanitize_diagnostic_text(raw)
    assert sanitized is not None
    assert "secret_user" not in sanitized
    assert "[local_path]/source.cpp" in sanitized


def test_analyze_optimized_compilation_error() -> None:
    """Verify that an optimized compilation failure targets optimized candidate."""
    eval_sum = _make_eval_summary(
        overall_verdict=VerificationVerdict.COMPILATION_ERROR,
        opt_comp_success=False,
    )
    diag = analyze_evaluation_failure(eval_sum)
    assert diag.failure_type == FailureType.COMPILATION_ERROR
    assert diag.candidate_type == "optimized"
    assert diag.is_repairable is True
    assert diag.compiler_error is not None
    assert "[local_path]" in diag.compiler_error


def test_analyze_official_example_mismatch() -> None:
    """Verify that an official example failure is classified as official mismatch."""
    case = TestCaseEvaluation(
        test_case_id="tc_1",
        name="Example 1",
        category="official_example",
        source="official_example",
        expected_output_status="official",
        expected_output=[0, 1],
        optimized_output=[-1, -1],
        official_passed=False,
        verdict="official_failed",
    )
    eval_sum = _make_eval_summary(
        overall_verdict=VerificationVerdict.OFFICIAL_EXAMPLE_FAILED,
        case_evals=[case],
    )
    tc_meta = TestCase(
        id="tc_1",
        name="Example 1",
        category="official_example",
        source="official_example",
        expected_output_status="official",
        input_data="nums = [2,7,11,15], target = 9",
        expected_output="[0, 1]",
    )
    test_gen = TestGenerationResult(
        problem_id=1,
        test_cases=[tc_meta],
    )

    diag = analyze_evaluation_failure(eval_sum, test_gen=test_gen)
    assert diag.failure_type == FailureType.OFFICIAL_EXAMPLE_MISMATCH
    assert diag.candidate_type == "optimized"
    assert diag.test_case_id == "tc_1"
    assert diag.failing_input == "nums = [2,7,11,15], target = 9"
    assert diag.is_repairable is True


def test_analyze_runtime_error() -> None:
    """Verify that a runtime abort is identified."""
    case = TestCaseEvaluation(
        test_case_id="tc_2",
        name="Boundary Case",
        category="boundary",
        source="ai_generated",
        expected_output_status="unverified",
        optimized_status=ExecutionStatus.RUNTIME_ERROR,
        verdict="runtime_error",
        details="SIGSEGV out of bounds access",
    )
    eval_sum = _make_eval_summary(
        overall_verdict=VerificationVerdict.RUNTIME_ERROR,
        case_evals=[case],
    )
    diag = analyze_evaluation_failure(eval_sum)
    assert diag.failure_type == FailureType.RUNTIME_ERROR
    assert diag.candidate_type == "optimized"
    assert diag.is_repairable is True


def test_analyze_differential_mismatch_not_repairable() -> None:
    """Verify that differential mismatches without official oracle are not marked repairable."""
    case = TestCaseEvaluation(
        test_case_id="tc_3",
        name="Edge Case",
        category="edge_case",
        source="ai_generated",
        expected_output_status="unverified",
        baseline_output=[0, 1],
        optimized_output=[0, 2],
        differential_agreement=False,
        verdict="differential_mismatch",
    )
    eval_sum = _make_eval_summary(
        overall_verdict=VerificationVerdict.DIFFERENTIAL_MISMATCH,
        case_evals=[case],
    )
    diag = analyze_evaluation_failure(eval_sum)
    assert diag.failure_type == FailureType.DIFFERENTIAL_MISMATCH
    assert diag.candidate_type == "both"
    assert diag.is_repairable is False  # Cannot declare winner without ground truth


def test_analyze_unsupported_execution() -> None:
    """Verify that unsupported contracts skip repair."""
    eval_sum = _make_eval_summary(
        overall_verdict=VerificationVerdict.UNSUPPORTED,
        notes=["ListNode* pointer type is outside supported MVP execution scope."],
    )
    diag = analyze_evaluation_failure(eval_sum)
    assert diag.failure_type == FailureType.UNSUPPORTED
    assert diag.is_repairable is False


def test_analyze_all_passed() -> None:
    """Verify that passed evaluations return failure_type NONE and is_repairable False."""
    eval_sum = _make_eval_summary(
        overall_verdict=VerificationVerdict.OFFICIAL_EXAMPLES_PASSED,
    )
    diag = analyze_evaluation_failure(eval_sum)
    assert diag.failure_type == FailureType.NONE
    assert diag.is_repairable is False
