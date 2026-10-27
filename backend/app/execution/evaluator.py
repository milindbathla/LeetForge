"""Differential evaluator running both C++ candidates against test suites and official examples."""

import tempfile
from pathlib import Path
from typing import Any

from app.execution.comparator import compare_outputs
from app.execution.compiler import compile_cpp_source
from app.execution.exceptions import InvalidInputError, SerializationError, UnsupportedTypeError
from app.execution.harness import generate_harness_code
from app.execution.runner import execute_binary
from app.execution.serializers import (
    normalize_expected_output,
    normalize_test_input,
    serialize_arg_to_line,
)
from app.models.evaluation import EvaluationSummary, TestCaseEvaluation, VerificationVerdict
from app.models.execution import (
    CandidateExecutionReport,
    CompilationResult,
    ExecutionResult,
    ExecutionStatus,
)
from app.models.solution import SolutionGenerationResult
from app.models.test_case import HarnessContract, TestGenerationResult


def evaluate_problem_solutions(
    solution_result: SolutionGenerationResult,
    test_result: TestGenerationResult,
    contract: HarnessContract | None = None,
    timeout_per_case: float = 2.0,
    compilation_timeout: float = 30.0,
) -> EvaluationSummary:
    """Compile and differentially evaluate baseline and optimized C++ solution candidates.

    Args:
        solution_result: Container with baseline and optimized solutions.
        test_result: Container with official and synthesized test cases.
        contract: Execution contract (defaults to test_result.harness_contract).
        timeout_per_case: Wall-clock limit in seconds per test execution.
        compilation_timeout: Wall-clock limit in seconds for compiling each candidate.

    Returns:
        EvaluationSummary: Detailed structured report containing compilation status,
                           official example validation, differential test metrics,
                           and high-level verification verdict.
    """
    exec_contract = contract or test_result.harness_contract
    if exec_contract is None:
        return EvaluationSummary(
            problem_id=solution_result.problem_id,
            overall_verdict=VerificationVerdict.UNSUPPORTED,
            confidence_assessment="No harness execution contract was provided or inferred.",
            notes=["Missing execution contract."],
        )

    # 1. Check if problem signature is within supported execution scope
    if not exec_contract.is_supported_for_execution:
        return EvaluationSummary(
            problem_id=solution_result.problem_id,
            total_test_cases=len(test_result.test_cases),
            overall_verdict=VerificationVerdict.UNSUPPORTED,
            confidence_assessment="Problem signature or data types are unsupported for local execution in MVP.",
            notes=[exec_contract.unsupported_reason or "Unsupported problem category."],
        )

    with tempfile.TemporaryDirectory(prefix=f"leetforge_eval_{solution_result.problem_id}_") as temp_dir:
        work_dir = Path(temp_dir)

        # 2. Generate shared C++ test harness source for both candidates
        try:
            baseline_src = generate_harness_code(solution_result.brute_force.code, exec_contract)
            optimized_src = generate_harness_code(solution_result.optimized.code, exec_contract)
        except UnsupportedTypeError as exc:
            return EvaluationSummary(
                problem_id=solution_result.problem_id,
                total_test_cases=len(test_result.test_cases),
                overall_verdict=VerificationVerdict.UNSUPPORTED,
                confidence_assessment=f"Harness generation failed: {exc}",
                notes=[str(exc)],
            )

        # 3. Compile both candidates once
        baseline_comp: CompilationResult = compile_cpp_source(
            source_code=baseline_src,
            output_dir=work_dir,
            binary_name="baseline",
            timeout=compilation_timeout,
        )

        optimized_comp: CompilationResult = compile_cpp_source(
            source_code=optimized_src,
            output_dir=work_dir,
            binary_name="optimized",
            timeout=compilation_timeout,
        )

        compilation_errors_count = (0 if baseline_comp.success else 1) + (0 if optimized_comp.success else 1)

        # If the primary candidate (optimized) fails to compile, report compilation error
        if not optimized_comp.success:
            opt_report = CandidateExecutionReport(
                candidate_type="optimized",
                compilation=optimized_comp,
                overall_status="compilation_failed",
            )
            base_report = CandidateExecutionReport(
                candidate_type="brute_force",
                compilation=baseline_comp,
                overall_status="compiled" if baseline_comp.success else "compilation_failed",
            )
            return EvaluationSummary(
                problem_id=solution_result.problem_id,
                total_test_cases=len(test_result.test_cases),
                compilation_errors=compilation_errors_count,
                overall_verdict=VerificationVerdict.COMPILATION_ERROR,
                confidence_assessment="Optimized C++ solution candidate failed compilation.",
                optimized_report=opt_report,
                baseline_report=base_report,
                notes=[optimized_comp.error_message or "Compilation error in optimized candidate."],
            )

        # 4. Iterate over test cases and execute both binaries
        case_evaluations: list[TestCaseEvaluation] = []
        base_results: list[ExecutionResult] = []
        opt_results: list[ExecutionResult] = []

        official_evaluated = 0
        official_passed_count = 0
        ai_evaluated = 0
        diff_compared = 0
        diff_agreements = 0
        diff_mismatches = 0
        runtime_errors_count = 0
        timeouts_count = 0

        for tc in test_result.test_cases:
            # Parse canonical arguments from test input
            try:
                args = normalize_test_input(tc.input_data, expected_arg_count=len(exec_contract.argument_types))
                lines = [
                    serialize_arg_to_line(val, ctype)
                    for val, ctype in zip(args, exec_contract.argument_types)
                ]
                input_payload = "\n".join(lines) + "\n"
            except (InvalidInputError, SerializationError) as exc:
                case_evaluations.append(
                    TestCaseEvaluation(
                        test_case_id=tc.id,
                        name=tc.name,
                        category=tc.category,
                        source=tc.source,
                        expected_output_status=tc.expected_output_status,
                        verdict="invalid_input",
                        details=f"Failed to normalize test input: {exc}",
                    )
                )
                continue

            # Run baseline candidate if compiled
            base_res: ExecutionResult | None = None
            if baseline_comp.success and baseline_comp.binary_path:
                base_res = execute_binary(
                    binary_path=baseline_comp.binary_path,
                    input_text=input_payload,
                    test_case_id=tc.id,
                    timeout=timeout_per_case,
                )
                base_results.append(base_res)
                if base_res.status == ExecutionStatus.TIMEOUT:
                    timeouts_count += 1
                elif base_res.status == ExecutionStatus.RUNTIME_ERROR:
                    runtime_errors_count += 1

            # Run optimized candidate
            opt_res = execute_binary(
                binary_path=optimized_comp.binary_path,  # type: ignore[arg-type]
                input_text=input_payload,
                test_case_id=tc.id,
                timeout=timeout_per_case,
            )
            opt_results.append(opt_res)
            if opt_res.status == ExecutionStatus.TIMEOUT:
                timeouts_count += 1
            elif opt_res.status == ExecutionStatus.RUNTIME_ERROR:
                runtime_errors_count += 1

            # Parse expected output
            norm_expected = normalize_expected_output(tc.expected_output)

            # Evaluate against official expected output
            official_passed: bool | None = None
            if tc.source == "official_example" and tc.expected_output_status == "official" and norm_expected is not None:
                official_evaluated += 1
                if opt_res.status == ExecutionStatus.SUCCESS:
                    official_passed = compare_outputs(
                        actual=opt_res.parsed_output,
                        expected=norm_expected,
                        strategy=exec_contract.comparison_strategy,
                    )
                    if official_passed:
                        official_passed_count += 1
                else:
                    official_passed = False
            elif tc.source == "ai_generated":
                ai_evaluated += 1

            # Evaluate differential agreement between baseline and optimized
            diff_agreement: bool | None = None
            if (
                base_res is not None
                and base_res.status == ExecutionStatus.SUCCESS
                and opt_res.status == ExecutionStatus.SUCCESS
            ):
                diff_compared += 1
                diff_agreement = compare_outputs(
                    actual=base_res.parsed_output,
                    expected=opt_res.parsed_output,
                    strategy=exec_contract.comparison_strategy,
                )
                if diff_agreement:
                    diff_agreements += 1
                else:
                    diff_mismatches += 1

            # Determine individual case verdict
            if opt_res.status == ExecutionStatus.TIMEOUT:
                case_verdict = "timeout"
            elif opt_res.status == ExecutionStatus.RUNTIME_ERROR:
                case_verdict = "runtime_error"
            elif official_passed is False:
                case_verdict = "official_failed"
            elif official_passed is True:
                case_verdict = "official_passed"
            elif diff_agreement is False:
                case_verdict = "differential_mismatch"
            elif diff_agreement is True:
                case_verdict = "differential_agreed"
            else:
                case_verdict = "executed"

            case_evaluations.append(
                TestCaseEvaluation(
                    test_case_id=tc.id,
                    name=tc.name,
                    category=tc.category,
                    source=tc.source,
                    expected_output_status=tc.expected_output_status,
                    baseline_output=base_res.parsed_output if base_res else None,
                    optimized_output=opt_res.parsed_output,
                    expected_output=norm_expected,
                    baseline_status=base_res.status if base_res else None,
                    optimized_status=opt_res.status,
                    official_passed=official_passed,
                    differential_agreement=diff_agreement,
                    verdict=case_verdict,
                )
            )

        # 5. Determine high-level overall verdict
        if official_evaluated > 0 and official_passed_count < official_evaluated:
            overall_verdict = VerificationVerdict.OFFICIAL_EXAMPLE_FAILED
            confidence = (
                f"Candidate failed {official_evaluated - official_passed_count} of {official_evaluated} "
                f"official LeetCode example(s)."
            )
        elif official_evaluated > 0 and official_passed_count == official_evaluated:
            if diff_mismatches > 0:
                overall_verdict = VerificationVerdict.DIFFERENTIAL_MISMATCH
                confidence = (
                    f"Passed all {official_passed_count} official examples, but baseline and optimized candidates "
                    f"disagreed on {diff_mismatches} test case(s)."
                )
            else:
                overall_verdict = VerificationVerdict.OFFICIAL_EXAMPLES_PASSED
                confidence = (
                    f"Passed all {official_passed_count} official examples and observed {diff_agreements} "
                    f"differential agreements. Note: Neither official examples nor differential agreement "
                    f"guarantee complete algorithmic correctness across all unobserved inputs."
                )
        elif diff_compared > 0:
            if diff_mismatches > 0:
                overall_verdict = VerificationVerdict.DIFFERENTIAL_MISMATCH
                confidence = f"Differential mismatch observed across {diff_mismatches} of {diff_compared} cases."
            else:
                overall_verdict = VerificationVerdict.DIFFERENTIAL_AGREEMENT
                confidence = (
                    f"Observed {diff_agreements} differential agreements without official example ground truth. "
                    f"Agreement indicates consistency between approaches, but does NOT prove correctness."
                )
        elif timeouts_count > 0:
            overall_verdict = VerificationVerdict.TIMEOUT
            confidence = f"Execution timed out on {timeouts_count} test case(s)."
        elif runtime_errors_count > 0:
            overall_verdict = VerificationVerdict.RUNTIME_ERROR
            confidence = f"Runtime errors encountered on {runtime_errors_count} test case(s)."
        else:
            overall_verdict = VerificationVerdict.INCONCLUSIVE
            confidence = "Execution completed with inconclusive verification evidence."

        opt_report = CandidateExecutionReport(
            candidate_type="optimized",
            compilation=optimized_comp,
            test_results=opt_results,
            overall_status="compiled_and_executed",
        )
        base_report = CandidateExecutionReport(
            candidate_type="brute_force",
            compilation=baseline_comp,
            test_results=base_results,
            overall_status="compiled_and_executed" if baseline_comp.success else "compilation_failed",
        )

        return EvaluationSummary(
            problem_id=solution_result.problem_id,
            total_test_cases=len(test_result.test_cases),
            official_cases_evaluated=official_evaluated,
            official_cases_passed=official_passed_count,
            ai_cases_evaluated=ai_evaluated,
            differential_cases_compared=diff_compared,
            differential_agreements=diff_agreements,
            differential_mismatches=diff_mismatches,
            compilation_errors=compilation_errors_count,
            runtime_errors=runtime_errors_count,
            timeouts=timeouts_count,
            overall_verdict=overall_verdict,
            confidence_assessment=confidence,
            baseline_report=base_report,
            optimized_report=opt_report,
            case_evaluations=case_evaluations,
        )
