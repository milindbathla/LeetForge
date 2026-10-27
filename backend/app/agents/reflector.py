"""LangChain-powered Reflection Agent for diagnosing and repairing C++ algorithmic failures."""

import logging
import time
from typing import Any

from app.agents.prompts import REFLECTION_GENERATION_PROMPT
from app.config import Settings, get_settings
from app.leetcode.schemas import LeetCodeProblem
from app.llm.client import get_structured_llm
from app.models.reflection import FailureDiagnostic, ReflectionResult, RepairAttempt

logger = logging.getLogger(__name__)


def _format_diagnostic_details(diagnostic: FailureDiagnostic) -> str:
    """Format structured diagnostic fields into readable bullet points for the prompt."""
    lines: list[str] = []
    if diagnostic.compiler_error:
        lines.append(f"- Compiler Diagnostic:\n{diagnostic.compiler_error}")
    if diagnostic.runtime_error:
        lines.append(f"- Runtime Error:\n{diagnostic.runtime_error}")
    if diagnostic.failing_input:
        lines.append(f"- Failing Test Input: {diagnostic.failing_input}")
    if diagnostic.expected_output:
        lines.append(f"- Expected Output: {diagnostic.expected_output}")
    if diagnostic.actual_output:
        lines.append(f"- Actual Candidate Output: {diagnostic.actual_output}")
    if diagnostic.differential_output:
        lines.append(f"- Alternative Candidate Output: {diagnostic.differential_output}")

    return "\n".join(lines) if lines else "- No specific diagnostic payload available."


def _format_previous_attempts(attempts: list[RepairAttempt] | None) -> str:
    """Format summaries of previous repair iterations for context."""
    if not attempts:
        return "None (First repair attempt)."

    lines: list[str] = []
    for att in attempts:
        analysis = att.reflection_analysis or "N/A"
        lines.append(
            f"- Attempt #{att.attempt_number} ({att.candidate_type}): "
            f"Fix status: {att.generation_status}, Verdict: {att.evaluation_verdict or 'N/A'}. "
            f"Diagnosis: {analysis[:120]}"
        )
    return "\n".join(lines)


def reflect_and_repair(
    problem: LeetCodeProblem,
    current_code: str,
    candidate_type: str,
    diagnostic: FailureDiagnostic,
    previous_attempts: list[RepairAttempt] | None = None,
    starter_code: str | None = None,
    max_attempts: int = 2,
    settings: Settings | None = None,
) -> ReflectionResult:
    """Invoke the LangChain reflection agent to diagnose a failure and generate a corrected C++ implementation.

    Args:
        problem: Validated LeetCode problem data.
        current_code: C++ source code of the failing candidate.
        candidate_type: 'optimized' or 'brute_force'.
        diagnostic: Structured failure diagnostic.
        previous_attempts: Prior repair history records.
        starter_code: Official C++ starter code for signature preservation.
        max_attempts: Bounded retry limit for LLM generation failures.
        settings: Application settings.

    Returns:
        ReflectionResult: Validated Pydantic model containing root cause, proposed fix, and corrected C++.

    Raises:
        RuntimeError: If model calls fail after max_attempts.
    """
    active_settings = settings or get_settings()
    starter = starter_code or problem.cpp_starter_code or "class Solution {\npublic:\n};\n"
    constraints_text = "\n".join(problem.constraints) if problem.constraints else "None specified."

    diagnostic_details = _format_diagnostic_details(diagnostic)
    prev_attempts_text = _format_previous_attempts(previous_attempts)

    prompt_inputs: dict[str, Any] = {
        "problem_id": problem.problem_id,
        "title": problem.title,
        "difficulty": problem.difficulty,
        "constraints": constraints_text,
        "starter_code": starter,
        "current_code": current_code,
        "candidate_type": candidate_type,
        "failure_type": diagnostic.failure_type.value,
        "explanation": diagnostic.explanation or "Observed failure during evaluation.",
        "diagnostic_details": diagnostic_details,
        "previous_attempts": prev_attempts_text,
    }

    structured_llm = get_structured_llm(ReflectionResult, settings=active_settings)
    chain = REFLECTION_GENERATION_PROMPT | structured_llm

    last_error: Exception | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            logger.info(
                "Invoking reflection agent for Problem #%s (attempt %s/%s, target: %s)",
                problem.problem_id,
                attempt,
                max_attempts,
                candidate_type,
            )
            result: ReflectionResult = chain.invoke(prompt_inputs)
            return result
        except Exception as exc:
            last_error = exc
            logger.warning(
                "Reflection attempt %s/%s failed for Problem #%s: %s",
                attempt,
                max_attempts,
                problem.problem_id,
                exc,
            )
            if attempt < max_attempts:
                time.sleep(1.0)

    raise RuntimeError(
        f"Reflection agent failed after {max_attempts} attempt(s) for Problem #{problem.problem_id}: {last_error}"
    ) from last_error
