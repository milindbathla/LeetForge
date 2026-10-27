"""LangChain-powered solution generation service for LeetCode problems."""

import logging
import re
from typing import Any

from langchain_core.runnables import Runnable
from pydantic import BaseModel, Field

from app.agents.prompts import SOLUTION_GENERATION_PROMPT
from app.config import Settings, get_settings
from app.leetcode.schemas import LeetCodeProblem
from app.llm.client import get_gemini_client
from app.llm.errors import SolutionGenerationError, classify_llm_exception
from app.models.solution import AlgorithmSolution, SolutionGenerationResult

logger = logging.getLogger(__name__)


class _LLMSolutionOutput(BaseModel):
    """Internal Pydantic schema requested from the LLM."""

    brute_force: AlgorithmSolution = Field(
        ...,
        description="Straightforward baseline candidate implementation.",
    )
    optimized: AlgorithmSolution = Field(
        ...,
        description="Optimized algorithmic candidate implementation.",
    )
    notes: list[str] = Field(
        default_factory=list,
        description="Key trade-offs, edge-case observations, or compatibility notes.",
    )


def _extract_primary_method_name(starter_code: str | None) -> str | None:
    """Extract the primary method name from the starter code for basic deterministic checks."""
    if not starter_code:
        return None
    # Match return_type methodName(
    match = re.search(r"\b([a-zA-Z_][a-zA-Z0-9_]*)\s*\([^)]*\)\s*(?:const)?\s*\{", starter_code)
    return match.group(1) if match else None


def generate_solutions(
    problem: LeetCodeProblem,
    settings: Settings | None = None,
    max_attempts: int = 2,
    **kwargs: Any,
) -> SolutionGenerationResult:
    """Generate brute-force baseline and optimized C++17 candidates for a problem.

    Args:
        problem: Validated LeetCode problem domain model.
        settings: Application settings. If None, default settings are used.
        max_attempts: Maximum generation attempts upon schema or parsing errors.
        **kwargs: Additional parameters forwarded to the LLM client.

    Returns:
        SolutionGenerationResult: Container with validated baseline and optimized solutions.

    Raises:
        ValueError: If solution generation fails after max_attempts.
    """
    cfg = settings or get_settings()

    # Format problem inputs for the prompt
    constraints_text = (
        "\n".join(f"- {c}" for c in problem.constraints)
        if problem.constraints
        else "No specific constraints provided."
    )
    examples_text = (
        "\n\n".join(
            f"Example {i+1}:\nInput: {ex.input}\nOutput: {ex.output}"
            + (f"\nExplanation: {ex.explanation}" if ex.explanation else "")
            for i, ex in enumerate(problem.examples)
        )
        if problem.examples
        else "No formal examples available."
    )
    starter_code = problem.cpp_starter_code or (
        "class Solution {\npublic:\n    // Signature not available from LeetCode\n};"
    )

    prompt_vars = {
        "problem_id": problem.problem_id,
        "title": problem.title,
        "difficulty": problem.difficulty,
        "starter_code": starter_code,
        "constraints": constraints_text,
        "examples": examples_text,
        "description": problem.description_text or problem.title,
    }

    # Initialize LangChain client and bind structured output
    client = get_gemini_client(settings=cfg, **kwargs)
    structured_llm: Runnable = client.with_structured_output(_LLMSolutionOutput)
    messages = SOLUTION_GENERATION_PROMPT.format_messages(**prompt_vars)

    last_error: Exception | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            raw_result: _LLMSolutionOutput = structured_llm.invoke(messages)

            # Perform non-destructive deterministic checks against starter signature
            notes = list(raw_result.notes)
            expected_method = _extract_primary_method_name(problem.cpp_starter_code)

            if expected_method:
                if expected_method not in raw_result.brute_force.code:
                    notes.append(
                        f"Warning: Expected method '{expected_method}' not found verbatim in baseline code."
                    )
                if expected_method not in raw_result.optimized.code:
                    notes.append(
                        f"Warning: Expected method '{expected_method}' not found verbatim in optimized code."
                    )

            return SolutionGenerationResult(
                problem_id=problem.problem_id,
                title=problem.title,
                slug=problem.slug,
                brute_force=raw_result.brute_force,
                optimized=raw_result.optimized,
                starter_code_used=problem.cpp_starter_code,
                generation_status="generated_unverified",
                notes=notes,
            )

        except Exception as exc:
            last_error = exc
            category, user_msg, is_retryable = classify_llm_exception(
                exc, operation=f"Solution generation for Problem #{problem.problem_id}"
            )
            logger.warning(
                "Solution generation attempt %d/%d failed [%s]: %s",
                attempt,
                max_attempts,
                category,
                exc,
            )
            if not is_retryable or attempt == max_attempts:
                msg = (
                    f"Solution generation failed after {max_attempts} attempts: {user_msg}"
                    if attempt == max_attempts and max_attempts > 1
                    else user_msg
                )
                raise SolutionGenerationError(category, msg, original_error=exc) from exc

    # Fallback if loop completes unexpectedly
    category, user_msg, _ = classify_llm_exception(
        last_error or RuntimeError("Unknown error"), operation="Solution generation"
    )
    fallback_msg = f"Solution generation failed after {max_attempts} attempts: {user_msg}"
    raise SolutionGenerationError(category, fallback_msg, original_error=last_error)
