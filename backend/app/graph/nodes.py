"""LangGraph node implementations and dependency injection container for LeetForge."""

from dataclasses import dataclass, field
import logging
from typing import Any, Callable

from app.agents.failure_analyzer import analyze_evaluation_failure as default_analyze_failure
from app.agents.reflector import reflect_and_repair as default_reflect_and_repair
from app.agents.solution_generator import generate_solutions as default_generate_solutions
from app.agents.test_generator import generate_test_cases as default_generate_tests
from app.config import Settings
from app.execution.evaluator import evaluate_problem_solutions as default_evaluate
from app.graph.state import LeetForgeState
from app.leetcode.client import get_problem as default_get_problem
from app.leetcode.schemas import LeetCodeProblem
from app.models.evaluation import EvaluationSummary, VerificationVerdict
from app.models.reflection import FailureDiagnostic, FailureType, ReflectionResult, RepairAttempt
from app.models.solution import SolutionGenerationResult
from app.models.test_case import TestGenerationResult
from app.llm.errors import SolutionGenerationError, classify_llm_exception

logger = logging.getLogger(__name__)


@dataclass
class GraphDependencies:
    """Dependency container for injecting services into workflow nodes for testability."""

    fetch_problem_fn: Callable[[int], LeetCodeProblem] = field(default=default_get_problem)
    generate_solutions_fn: Callable[..., SolutionGenerationResult] = field(default=default_generate_solutions)
    generate_tests_fn: Callable[..., TestGenerationResult] = field(default=default_generate_tests)
    evaluate_fn: Callable[..., EvaluationSummary] = field(default=default_evaluate)
    analyze_failure_fn: Callable[..., FailureDiagnostic] = field(default=default_analyze_failure)
    reflect_and_repair_fn: Callable[..., ReflectionResult] = field(default=default_reflect_and_repair)
    max_repair_attempts: int = 3
    settings: Settings | None = None


class GraphNodes:
    """Class encapsulating LangGraph node functions bound to an injected dependency container."""

    def __init__(self, deps: GraphDependencies | None = None) -> None:
        self.deps = deps or GraphDependencies()

    def fetch_problem(self, state: LeetForgeState) -> dict[str, Any]:
        """Node A: Ingest and validate LeetCode problem data."""
        problem_id = state.get("problem_id")
        if not isinstance(problem_id, int) or problem_id <= 0:
            return {
                "current_stage": "fetch_problem",
                "status": "failed",
                "error": f"Invalid problem ID '{problem_id}'. Problem ID must be a positive integer.",
                "warnings": [f"Validation rejected problem ID '{problem_id}'."],
            }

        try:
            problem = self.deps.fetch_problem_fn(problem_id)
            return {
                "current_stage": "fetch_problem",
                "status": "running",
                "problem": problem,
                "error": None,
                "repair_attempts": state.get("repair_attempts", 0),
                "repair_history": state.get("repair_history") or [],
                "max_repair_attempts": min(
                    state.get("max_repair_attempts", self.deps.max_repair_attempts),
                    self.deps.max_repair_attempts,
                ),
                "repair_status": state.get("repair_status", "not_needed"),
            }
        except Exception as exc:
            logger.warning("fetch_problem failed for Problem #%s: %s", problem_id, exc)
            return {
                "current_stage": "fetch_problem",
                "status": "failed",
                "error": f"Failed to retrieve LeetCode problem #{problem_id}: {exc}",
                "error_category": "PROBLEM_NOT_FOUND",
                "failed_stage": "fetch_problem",
                "warnings": [f"Problem retrieval error: {exc}"],
            }

    def generate_solutions(self, state: LeetForgeState) -> dict[str, Any]:
        """Node B: Synthesize baseline and optimized C++17 algorithm solutions using Gemini."""
        problem = state.get("problem")
        if problem is None:
            return {
                "current_stage": "generate_solutions",
                "status": "failed",
                "error": "Cannot generate solutions: problem data is missing from graph state.",
                "error_category": "MISSING_PREREQUISITE",
                "failed_stage": "generate_solutions",
                "warnings": ["generate_solutions invoked without problem context."],
            }

        try:
            solutions = self.deps.generate_solutions_fn(problem, settings=self.deps.settings)
            return {
                "current_stage": "generate_solutions",
                "status": "running",
                "solutions": solutions,
                "warnings": list(solutions.notes),
                "error": None,
            }
        except Exception as exc:
            logger.warning("generate_solutions failed for Problem #%s: %s", problem.problem_id, exc)
            if isinstance(exc, SolutionGenerationError):
                err_cat = exc.category
                user_msg = exc.user_message
            else:
                err_cat, user_msg, _ = classify_llm_exception(exc, operation="Solution generation")
            error_msg = (
                user_msg
                if "solution generation failed" in user_msg.lower()
                else f"Solution generation failed for Problem #{problem.problem_id}: {user_msg}"
            )
            return {
                "current_stage": "generate_solutions",
                "status": "failed",
                "error": error_msg,
                "error_category": err_cat,
                "failed_stage": "generate_solutions",
                "warnings": [f"Solution generation error [{err_cat}]: {user_msg}"],
            }

    def generate_tests(self, state: LeetForgeState) -> dict[str, Any]:
        """Node C: Extract official examples, synthesize edge cases, and infer harness contract."""
        problem = state.get("problem")
        if problem is None:
            return {
                "current_stage": "generate_tests",
                "status": "failed",
                "error": "Cannot generate tests: problem data is missing from graph state.",
                "error_category": "MISSING_PREREQUISITE",
                "failed_stage": "generate_tests",
                "warnings": ["generate_tests invoked without problem context."],
            }

        try:
            # Generation-only production jobs must not pay for an extra Gemini call
            # to synthesize tests that the server is not allowed or configured to execute.
            # Injected test doubles without settings retain the historical count.
            execution_enabled = (
                self.deps.settings is None or self.deps.settings.is_execution_enabled
            )
            test_generation = self.deps.generate_tests_fn(
                problem,
                count=8 if execution_enabled else 0,
                settings=self.deps.settings,
            )
            warnings = list(test_generation.notes)
            if not test_generation.test_cases:
                warnings.append("No official examples or synthesized test cases were produced.")

            return {
                "current_stage": "generate_tests",
                "status": "running",
                "test_generation": test_generation,
                "warnings": warnings,
                "error": None,
            }
        except Exception as exc:
            logger.warning("generate_tests failed for Problem #%s: %s", problem.problem_id, exc)
            err_cat, user_msg, _ = classify_llm_exception(exc, operation="Test generation")
            return {
                "current_stage": "generate_tests",
                "status": "failed",
                "error": user_msg,
                "error_category": err_cat,
                "failed_stage": "generate_tests",
                "warnings": [f"Test generation error [{err_cat}]: {user_msg}"],
            }

    def evaluate_candidates(self, state: LeetForgeState) -> dict[str, Any]:
        """Node D: Compile C++ solutions with deterministic harness and execute test suite."""
        solutions = state.get("solutions")
        test_gen = state.get("test_generation")

        if solutions is None or test_gen is None:
            return {
                "current_stage": "evaluate_candidates",
                "status": "failed",
                "error": "Evaluation aborted: missing solutions or test suite in graph state.",
                "warnings": ["evaluate_candidates invoked with incomplete prerequisites."],
            }

        # Check if code execution is disabled or remote sandbox is active
        settings = self.deps.settings
        if settings is None and self.deps.evaluate_fn is default_evaluate:
            from app.config import get_settings
            settings = get_settings()

        if settings is not None and not settings.is_execution_enabled:
            evaluation = EvaluationSummary(
                problem_id=solutions.problem_id,
                total_test_cases=len(test_gen.test_cases) if test_gen else 0,
                overall_verdict=VerificationVerdict.NOT_PERFORMED,
                confidence_assessment=(
                    "C++ code execution is disabled on the server. "
                    "Solutions were generated by AI but were not compiled or tested."
                ),
                execution_backend="none",
                notes=["Code execution skipped (no execution backend configured)."],
            )
            return {
                "current_stage": "evaluate_candidates",
                "status": "running",
                "solutions": solutions,
                "evaluation": evaluation,
                "repair_history": list(state.get("repair_history") or []),
                "best_solution_code": state.get("best_solution_code") or solutions.optimized.code,
                "best_evaluation": evaluation,
                "warnings": ["Code execution is disabled; verification was not performed."],
                "error": None,
            }

        try:
            try:
                evaluation = self.deps.evaluate_fn(solutions, test_gen, settings=settings)
            except TypeError:
                evaluation = self.deps.evaluate_fn(solutions, test_gen)
            warnings = list(evaluation.notes)

            # Check if this evaluation is following a repair iteration
            history = list(state.get("repair_history") or [])
            best_code = state.get("best_solution_code") or solutions.optimized.code
            best_eval = state.get("best_evaluation")
            updated_solutions = solutions

            if history and history[-1].evaluation_verdict is None:
                last_attempt = history[-1].model_copy()
                last_attempt.evaluation_verdict = evaluation.overall_verdict.value
                last_attempt.official_cases_passed = evaluation.official_cases_passed
                last_attempt.official_cases_evaluated = evaluation.official_cases_evaluated
                last_attempt.differential_agreements = evaluation.differential_agreements

                # Assess improvement or regression against previous best
                if best_eval is not None:
                    prev_passed = best_eval.official_cases_passed
                    curr_passed = evaluation.official_cases_passed
                    if curr_passed > prev_passed:
                        last_attempt.is_improvement = True
                        last_attempt.is_regression = False
                        best_code = solutions.optimized.code
                        best_eval = evaluation
                        warnings.append(
                            f"Repair attempt #{last_attempt.attempt_number} improved official pass rate "
                            f"({curr_passed}/{evaluation.official_cases_evaluated})."
                        )
                    elif curr_passed < prev_passed:
                        last_attempt.is_regression = True
                        last_attempt.is_improvement = False
                        warnings.append(
                            f"Repair attempt #{last_attempt.attempt_number} caused regression "
                            f"(passed {curr_passed} vs prior {prev_passed}). Rolling back candidate code."
                        )
                        # Rollback candidate to best known code
                        updated_solutions = solutions.model_copy(deep=True)
                        if last_attempt.candidate_type == "optimized":
                            updated_solutions.optimized.code = best_code
                        else:
                            updated_solutions.brute_force.code = best_code
                    else:
                        if (
                            evaluation.overall_verdict == VerificationVerdict.OFFICIAL_EXAMPLES_PASSED
                            and best_eval.overall_verdict != VerificationVerdict.OFFICIAL_EXAMPLES_PASSED
                        ):
                            last_attempt.is_improvement = True
                            last_attempt.is_regression = False
                            best_code = solutions.optimized.code
                            best_eval = evaluation
                        else:
                            last_attempt.is_improvement = False
                            last_attempt.is_regression = False
                else:
                    best_eval = evaluation
                    best_code = solutions.optimized.code

                history[-1] = last_attempt
            else:
                # Initial evaluation baseline
                if best_eval is None:
                    best_eval = evaluation
                    best_code = solutions.optimized.code

            return {
                "current_stage": "evaluate_candidates",
                "status": "running",
                "solutions": updated_solutions,
                "evaluation": evaluation,
                "repair_history": history,
                "best_solution_code": best_code,
                "best_evaluation": best_eval,
                "warnings": warnings,
                "error": None,
            }
        except Exception as exc:
            logger.warning("evaluate_candidates failed: %s", exc)
            return {
                "current_stage": "evaluate_candidates",
                "status": "failed",
                "error": f"Candidate evaluation infrastructure failed: {exc}",
                "error_category": "EVALUATION_FAILED",
                "failed_stage": "evaluate_candidates",
                "warnings": [f"Evaluation runtime error: {exc}"],
            }

    def analyze_failure(self, state: LeetForgeState) -> dict[str, Any]:
        """Node E: Inspect EvaluationSummary to extract structured failure evidence and repairability."""
        evaluation = state.get("evaluation")
        solutions = state.get("solutions")
        test_gen = state.get("test_generation")
        repair_attempts = state.get("repair_attempts", 0)
        max_attempts = state.get("max_repair_attempts", self.deps.max_repair_attempts)

        if evaluation is None:
            return {
                "current_stage": "analyze_failure",
                "repair_status": "failed",
                "failure_diagnostic": None,
                "warnings": ["Failure analysis invoked without evaluation summary."],
            }

        diag = self.deps.analyze_failure_fn(evaluation, solutions, test_gen)
        warnings: list[str] = []

        if not diag.is_repairable:
            if diag.failure_type == FailureType.NONE:
                repair_status = "not_needed"
            elif diag.failure_type == FailureType.UNSUPPORTED:
                repair_status = "unsupported"
            else:
                repair_status = "inconclusive"
        elif max_attempts <= 0:
            repair_status = "disabled"
            warnings.append("Self-repair reflection loop is disabled (max_repair_attempts = 0).")
        elif repair_attempts >= max_attempts:
            repair_status = "budget_exhausted"
            warnings.append(
                f"Repair budget exhausted ({repair_attempts}/{max_attempts} attempts used). "
                f"Halting self-correction loop."
            )
        else:
            repair_status = "in_progress"
            warnings.append(
                f"Identified repairable failure '{diag.failure_type.value}' targeting {diag.candidate_type} candidate. "
                f"Budget: {repair_attempts}/{max_attempts} used."
            )

        return {
            "current_stage": "analyze_failure",
            "failure_diagnostic": diag,
            "current_repair_target": diag.candidate_type,
            "repair_status": repair_status,
            "warnings": warnings,
        }

    def reflect_and_repair(self, state: LeetForgeState) -> dict[str, Any]:
        """Node F: Invoke reflection agent with failure evidence to synthesize a corrected C++ candidate."""
        problem = state.get("problem")
        solutions = state.get("solutions")
        diag = state.get("failure_diagnostic")
        history = list(state.get("repair_history") or [])
        repair_attempts = state.get("repair_attempts", 0)
        max_attempts = state.get("max_repair_attempts", self.deps.max_repair_attempts)

        new_attempt_num = repair_attempts + 1

        if problem is None or solutions is None or diag is None:
            return {
                "current_stage": "reflect_and_repair",
                "repair_status": "failed",
                "repair_attempts": new_attempt_num,
                "error": "Reflection aborted: missing problem, solution, or diagnostic context in state.",
                "warnings": ["reflect_and_repair invoked with incomplete prerequisites."],
            }

        target = diag.candidate_type if diag.candidate_type in ("optimized", "brute_force") else "optimized"
        current_candidate = solutions.optimized if target == "optimized" else solutions.brute_force
        original_code = current_candidate.code

        try:
            reflection = self.deps.reflect_and_repair_fn(
                problem=problem,
                current_code=original_code,
                candidate_type=target,
                diagnostic=diag,
                previous_attempts=history,
                starter_code=solutions.starter_code_used,
                settings=self.deps.settings,
            )

            # Check if reflection returned code identical to the existing candidate (no-progress)
            if reflection.corrected_code.strip() == original_code.strip():
                attempt_record = RepairAttempt(
                    attempt_number=new_attempt_num,
                    candidate_type=target,
                    failure_type=diag.failure_type,
                    original_code=original_code,
                    corrected_code=None,
                    reflection_analysis=reflection.root_cause_analysis,
                    generation_status="identical_code",
                    evaluation_summary="Reflection returned code identical to existing candidate without alterations.",
                )
                return {
                    "current_stage": "reflect_and_repair",
                    "repair_history": history + [attempt_record],
                    "repair_attempts": new_attempt_num,
                    "repair_status": "failed",
                    "warnings": [
                        f"Repair attempt #{new_attempt_num} detected identical code; no progress possible."
                    ],
                }

            # Valid new repair candidate produced
            attempt_record = RepairAttempt(
                attempt_number=new_attempt_num,
                candidate_type=target,
                failure_type=diag.failure_type,
                original_code=original_code,
                corrected_code=reflection.corrected_code,
                reflection_analysis=reflection.root_cause_analysis,
                generation_status="success",
            )

            # Update solution candidate with repaired code
            updated_solutions = solutions.model_copy(deep=True)
            if target == "optimized":
                updated_solutions.optimized.code = reflection.corrected_code
            else:
                updated_solutions.brute_force.code = reflection.corrected_code

            return {
                "current_stage": "reflect_and_repair",
                "solutions": updated_solutions,
                "repair_history": history + [attempt_record],
                "repair_attempts": new_attempt_num,
                "repair_status": "in_progress",
                "warnings": [
                    f"Generated repair attempt #{new_attempt_num} for {target} candidate "
                    f"(strategy: {reflection.proposed_fix[:80]}...)."
                ],
                "error": None,
            }

        except Exception as exc:
            logger.warning("reflect_and_repair failed on attempt #%s: %s", new_attempt_num, exc)
            attempt_record = RepairAttempt(
                attempt_number=new_attempt_num,
                candidate_type=target,
                failure_type=diag.failure_type,
                original_code=original_code,
                corrected_code=None,
                reflection_analysis=None,
                generation_status="failed",
                evaluation_summary=f"Reflection agent invocation error: {exc}",
            )
            return {
                "current_stage": "reflect_and_repair",
                "repair_history": history + [attempt_record],
                "repair_attempts": new_attempt_num,
                "repair_status": "failed",
                "warnings": [f"Reflection agent failed on attempt #{new_attempt_num}: {exc}"],
            }

    def finalize_result(self, state: LeetForgeState) -> dict[str, Any]:
        """Node G: Assemble structured final report distinguishing operational, algorithmic, and repair outcomes."""
        error = state.get("error")
        evaluation = state.get("evaluation")
        test_gen = state.get("test_generation")
        repair_status = state.get("repair_status", "not_needed")
        repair_attempts = state.get("repair_attempts", 0)
        warnings: list[str] = []

        if error:
            final_status = "failed"
        elif evaluation is not None:
            if evaluation.overall_verdict == VerificationVerdict.UNSUPPORTED:
                final_status = "unsupported"
            elif evaluation.overall_verdict == VerificationVerdict.INCONCLUSIVE:
                final_status = "inconclusive"
            else:
                final_status = "completed"

            if evaluation.overall_verdict == VerificationVerdict.NOT_PERFORMED:
                warnings.append("Code execution is disabled or not configured; verification was not performed.")
            elif repair_status == "budget_exhausted":
                warnings.append(
                    f"Workflow finalized after exhausting repair budget ({repair_attempts} attempts). "
                    f"Final evaluation verdict: {evaluation.overall_verdict.value}."
                )
            elif repair_status == "improved":
                warnings.append(f"Workflow successfully repaired solution in {repair_attempts} attempt(s).")
        elif test_gen is not None:
            contract = test_gen.harness_contract
            if contract and not contract.is_supported_for_execution:
                final_status = "unsupported"
                warnings.append(contract.unsupported_reason or "Problem type is unsupported for local execution in MVP.")
            elif not test_gen.test_cases:
                final_status = "failed"
                error = "Workflow completed without executable test cases."
            else:
                final_status = "inconclusive"
        else:
            final_status = "failed"
            if not error:
                error = "Workflow terminated prematurely without producing results."

        return {
            "current_stage": "finalize_result",
            "status": final_status,
            "error": error,
            "error_category": state.get("error_category"),
            "failed_stage": state.get("failed_stage") if final_status == "failed" else None,
            "warnings": warnings,
            "repair_attempts": repair_attempts,
            "repair_history": state.get("repair_history") or [],
            "repair_status": repair_status,
        }


# Default module-level node instances
_default_nodes = GraphNodes()
fetch_problem = _default_nodes.fetch_problem
generate_solutions = _default_nodes.generate_solutions
generate_tests = _default_nodes.generate_tests
evaluate_candidates = _default_nodes.evaluate_candidates
analyze_failure = _default_nodes.analyze_failure
reflect_and_repair = _default_nodes.reflect_and_repair
finalize_result = _default_nodes.finalize_result
