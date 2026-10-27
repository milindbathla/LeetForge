"""Deterministic failure analysis for LeetForge evaluation results."""

import json
import re
from typing import Any

from app.models.evaluation import EvaluationSummary, TestCaseEvaluation, VerificationVerdict
from app.models.execution import ExecutionStatus
from app.models.reflection import FailureDiagnostic, FailureType
from app.models.solution import SolutionGenerationResult
from app.models.test_case import TestGenerationResult

# Limit raw error string length to prevent prompt bloat and token exhaustion
MAX_DIAGNOSTIC_TEXT_LENGTH = 1500


def sanitize_diagnostic_text(text: str | None) -> str | None:
    """Strip local filesystem paths and cap string length to avoid leaking local environment.

    Args:
        text: Raw compiler or runtime error message.

    Returns:
        str | None: Sanitized, bounded error description.
    """
    if not text:
        return text

    # Strip Windows or Unix filesystem paths
    sanitized = re.sub(r"[A-Za-z]:\\[^:\n\r]+", "[local_path]/source.cpp", text)
    sanitized = re.sub(r"/(?:tmp|var|home|usr)/[^\s:\n\r]+", "[local_path]/source.cpp", sanitized)

    # Cap length
    if len(sanitized) > MAX_DIAGNOSTIC_TEXT_LENGTH:
        sanitized = sanitized[:MAX_DIAGNOSTIC_TEXT_LENGTH] + "\n... [truncated for brevity]"

    return sanitized.strip()


def _format_payload(val: Any) -> str | None:
    """Serialize output or input object to a clean string representation."""
    if val is None:
        return None
    if isinstance(val, (dict, list, int, float, bool)):
        try:
            return json.dumps(val)
        except Exception:
            return str(val)
    return str(val)


def analyze_evaluation_failure(
    evaluation: EvaluationSummary,
    solutions: SolutionGenerationResult | None = None,
    test_gen: TestGenerationResult | None = None,
) -> FailureDiagnostic:
    """Deterministically analyze an EvaluationSummary to produce a structured FailureDiagnostic.

    Prioritizes failures in the primary (optimized) candidate:
    1. Optimized candidate compilation failure.
    2. Baseline candidate compilation failure (if optimized is unverified).
    3. Optimized candidate runtime abort or uncaught exception.
    4. Optimized candidate timeout.
    5. Official example output mismatch (definitive bug in optimized candidate).
    6. Differential mismatch (disagreement without authoritative oracle).
    7. Unsupported execution contract.
    8. Successful verification (no failure).

    Args:
        evaluation: Completed differential evaluation report.
        solutions: Optional solution container for candidate context.
        test_gen: Optional test generation container for test case context.

    Returns:
        FailureDiagnostic: Structured failure diagnosis indicating target and repairability.
    """
    # 1. Unsupported problem category or harness failure
    if evaluation.overall_verdict == VerificationVerdict.UNSUPPORTED:
        reason = evaluation.notes[0] if evaluation.notes else "Problem signature is unsupported for local execution."
        return FailureDiagnostic(
            failure_type=FailureType.UNSUPPORTED,
            candidate_type="none",
            explanation=f"Execution unsupported: {reason}",
            is_repairable=False,
        )

    # 2. Optimized Compilation Error
    if evaluation.optimized_report and not evaluation.optimized_report.compilation.success:
        raw_error = (
            evaluation.optimized_report.compilation.stderr
            or evaluation.optimized_report.compilation.error_message
            or "Compilation failed with non-zero exit code."
        )
        return FailureDiagnostic(
            failure_type=FailureType.COMPILATION_ERROR,
            candidate_type="optimized",
            compiler_error=sanitize_diagnostic_text(raw_error),
            explanation="Optimized C++ solution failed compilation.",
            is_repairable=True,
        )

    # 3. Baseline Compilation Error (only target if optimized needs baseline for comparison)
    if evaluation.baseline_report and not evaluation.baseline_report.compilation.success:
        # If optimized succeeded on official examples, baseline failure is secondary
        if evaluation.official_cases_evaluated > 0 and evaluation.official_cases_passed == evaluation.official_cases_evaluated:
            # Optimized is already verified by official examples
            return FailureDiagnostic(
                failure_type=FailureType.NONE,
                candidate_type="none",
                explanation="Optimized candidate passed official examples; baseline compilation failure is ignored.",
                is_repairable=False,
            )
        raw_error = (
            evaluation.baseline_report.compilation.stderr
            or evaluation.baseline_report.compilation.error_message
            or "Baseline compilation failed."
        )
        return FailureDiagnostic(
            failure_type=FailureType.COMPILATION_ERROR,
            candidate_type="brute_force",
            compiler_error=sanitize_diagnostic_text(raw_error),
            explanation="Baseline C++ candidate failed compilation, blocking differential evaluation.",
            is_repairable=True,
        )

    # 4. Check individual test cases for runtime errors, timeouts, and official mismatches
    test_lookup = {tc.id: tc for tc in test_gen.test_cases} if test_gen else {}

    # 4a. Official Example Mismatch in Optimized Candidate
    for case in evaluation.case_evaluations:
        if case.official_passed is False:
            tc_meta = test_lookup.get(case.test_case_id)
            input_str = tc_meta.input_data if tc_meta else None
            return FailureDiagnostic(
                failure_type=FailureType.OFFICIAL_EXAMPLE_MISMATCH,
                candidate_type="optimized",
                test_case_id=case.test_case_id,
                failing_input=input_str,
                expected_output=_format_payload(case.expected_output),
                actual_output=_format_payload(case.optimized_output),
                explanation=(
                    f"Official example '{case.name}' failed. Expected {_format_payload(case.expected_output)} "
                    f"but optimized solution produced {_format_payload(case.optimized_output)}."
                ),
                is_repairable=True,
            )

    # 4b. Runtime Error in Optimized Candidate
    for case in evaluation.case_evaluations:
        if case.optimized_status == ExecutionStatus.RUNTIME_ERROR or case.verdict == "runtime_error":
            tc_meta = test_lookup.get(case.test_case_id)
            input_str = tc_meta.input_data if tc_meta else None
            return FailureDiagnostic(
                failure_type=FailureType.RUNTIME_ERROR,
                candidate_type="optimized",
                test_case_id=case.test_case_id,
                failing_input=input_str,
                runtime_error=sanitize_diagnostic_text(case.details or "Process terminated with runtime error."),
                explanation=f"Runtime error occurred while executing test case '{case.name}'.",
                is_repairable=True,
            )

    # 4c. Timeout in Optimized Candidate
    for case in evaluation.case_evaluations:
        if case.optimized_status == ExecutionStatus.TIMEOUT or case.verdict == "timeout":
            tc_meta = test_lookup.get(case.test_case_id)
            input_str = tc_meta.input_data if tc_meta else None
            return FailureDiagnostic(
                failure_type=FailureType.TIMEOUT,
                candidate_type="optimized",
                test_case_id=case.test_case_id,
                failing_input=input_str,
                explanation=f"Execution timed out while evaluating test case '{case.name}'.",
                is_repairable=True,
            )

    # 5. Differential Mismatch (Agreement failure without official ground truth)
    for case in evaluation.case_evaluations:
        if case.differential_agreement is False or case.verdict == "differential_mismatch":
            tc_meta = test_lookup.get(case.test_case_id)
            input_str = tc_meta.input_data if tc_meta else None
            # Do NOT assume optimized is wrong without independent evidence
            return FailureDiagnostic(
                failure_type=FailureType.DIFFERENTIAL_MISMATCH,
                candidate_type="both",
                test_case_id=case.test_case_id,
                failing_input=input_str,
                actual_output=_format_payload(case.optimized_output),
                differential_output=_format_payload(case.baseline_output),
                explanation=(
                    f"Differential mismatch on test case '{case.name}': baseline produced "
                    f"{_format_payload(case.baseline_output)} while optimized produced "
                    f"{_format_payload(case.optimized_output)}. Neither candidate is definitively proven incorrect."
                ),
                is_repairable=False,  # Unresolved disagreement without ground truth oracle
            )

    # 6. Fallback checks for overall verdicts if case_evaluations did not contain matching items
    if evaluation.overall_verdict == VerificationVerdict.OFFICIAL_EXAMPLE_FAILED:
        return FailureDiagnostic(
            failure_type=FailureType.OFFICIAL_EXAMPLE_MISMATCH,
            candidate_type="optimized",
            explanation=evaluation.confidence_assessment or "Official example verification failed.",
            is_repairable=True,
        )

    if evaluation.overall_verdict == VerificationVerdict.COMPILATION_ERROR:
        return FailureDiagnostic(
            failure_type=FailureType.COMPILATION_ERROR,
            candidate_type="optimized",
            compiler_error=evaluation.notes[0] if evaluation.notes else None,
            explanation=evaluation.confidence_assessment or "Candidate failed compilation.",
            is_repairable=True,
        )

    if evaluation.overall_verdict == VerificationVerdict.RUNTIME_ERROR:
        return FailureDiagnostic(
            failure_type=FailureType.RUNTIME_ERROR,
            candidate_type="optimized",
            runtime_error=evaluation.notes[0] if evaluation.notes else None,
            explanation=evaluation.confidence_assessment or "Runtime error occurred during evaluation.",
            is_repairable=True,
        )

    if evaluation.overall_verdict == VerificationVerdict.TIMEOUT:
        return FailureDiagnostic(
            failure_type=FailureType.TIMEOUT,
            candidate_type="optimized",
            explanation=evaluation.confidence_assessment or "Execution timed out.",
            is_repairable=True,
        )

    # 7. Top-level Verification Passed or Inconclusive with No Actionable Failure
    if evaluation.overall_verdict in (
        VerificationVerdict.OFFICIAL_EXAMPLES_PASSED,
        VerificationVerdict.DIFFERENTIAL_AGREEMENT,
    ):
        return FailureDiagnostic(
            failure_type=FailureType.NONE,
            candidate_type="none",
            explanation="All evaluated test cases and official examples passed successfully.",
            is_repairable=False,
        )

    # 8. Fallback for generic or unhandled verdicts
    return FailureDiagnostic(
        failure_type=FailureType.NONE,
        candidate_type="none",
        explanation=f"Evaluation completed with verdict {evaluation.overall_verdict}. No actionable repair target.",
        is_repairable=False,
    )
