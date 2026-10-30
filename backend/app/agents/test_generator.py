"""Intelligent test generation service combining official examples and synthesized edge cases."""

import logging
import re
from typing import Any

from langchain_core.runnables import Runnable
from pydantic import BaseModel, Field

from app.agents.prompts import TEST_GENERATION_PROMPT
from app.config import Settings, get_settings
from app.execution.serializers import parse_cpp_parameter_decl, split_cpp_params
from app.leetcode.schemas import LeetCodeProblem
from app.llm.client import get_gemini_client
from app.models.test_case import (
    ComparisonStrategy,
    HarnessContract,
    TestCase,
    TestGenerationResult,
)

logger = logging.getLogger(__name__)


class _AITestCaseItem(BaseModel):
    """Pydantic model for individual AI-synthesized test cases."""

    name: str = Field(..., description="Scenario description.")
    category: str = Field(
        ...,
        description="Category: boundary, edge_case, adversarial, or normal.",
    )
    input_data: str = Field(..., description="Formatted input arguments.")
    expected_output: str | None = Field(default=None, description="Proposed expected output.")
    explanation: str | None = Field(default=None, description="Reason for test scenario.")


class _LLMTestOutput(BaseModel):
    """Internal Pydantic schema requested from the LLM for test synthesis."""

    test_cases: list[_AITestCaseItem] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


def infer_harness_contract(problem: LeetCodeProblem) -> HarnessContract:
    """Infer a shared execution harness contract from the C++ starter code and problem statement."""
    starter = problem.cpp_starter_code or ""
    desc_lower = (problem.description_text or "").lower()

    # Default fallbacks
    method_name = "solve"
    return_type = "int"
    argument_types: list[str] = []
    is_supported = True
    unsupported_reason: str | None = None

    # Parse return_type methodName(args)
    sig_match = re.search(
        r"(?:(?:public|private|protected):\s*)?([a-zA-Z0-9_<>\*:\s]+?)\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*\(([^)]*)\)",
        starter,
    )
    if sig_match:
        raw_ret = sig_match.group(1).strip()
        raw_ret = re.sub(r"^(?:public|private|protected):\s*", "", raw_ret, flags=re.IGNORECASE)
        raw_ret = re.sub(r"^virtual\s+", "", raw_ret, flags=re.IGNORECASE)
        return_type = raw_ret.strip()
        method_name = sig_match.group(2).strip()
        raw_args = sig_match.group(3).strip()
        if raw_args:
            parsed = [parse_cpp_parameter_decl(arg) for arg in split_cpp_params(raw_args)]
            argument_types = [decl for decl, _ in parsed if decl]

    # Infer comparison strategy
    if "treenode" in starter.lower():
        strategy = ComparisonStrategy.TREE_EQUALITY
    elif "listnode" in starter.lower():
        strategy = ComparisonStrategy.LINKED_LIST_EQUALITY
    elif return_type in ("double", "float"):
        strategy = ComparisonStrategy.FLOAT_TOLERANCE
    elif return_type == "void" and any("&" in a for a in argument_types):
        strategy = ComparisonStrategy.IN_PLACE_MODIFICATION
    elif "any order" in desc_lower or "in any order" in desc_lower:
        strategy = ComparisonStrategy.ORDER_INSENSITIVE_ARRAY
    else:
        strategy = ComparisonStrategy.EXACT_MATCH

    # Check for unsupported categories (interactive, concurrency, design)
    if any(tag.lower() in ("concurrency", "interactive", "design") for tag in problem.topic_tags):
        is_supported = False
        unsupported_reason = "Interactive, concurrency, or custom design problem types are deferred past MVP."
    elif not starter or "class Solution" not in starter:
        is_supported = False
        unsupported_reason = "No standard 'class Solution' starter template found."

    return HarnessContract(
        problem_id=problem.problem_id,
        method_name=method_name,
        argument_types=argument_types,
        return_type=return_type,
        comparison_strategy=strategy,
        supports_differential_testing=True,
        is_supported_for_execution=is_supported,
        unsupported_reason=unsupported_reason,
    )


def generate_test_cases(
    problem: LeetCodeProblem,
    count: int = 8,
    target_ai_cases: int | None = None,
    settings: Settings | None = None,
    max_attempts: int = 2,
    **kwargs: Any,
) -> TestGenerationResult:
    """Generate a comprehensive test suite combining official examples and synthesized cases.

    Args:
        problem: Validated LeetCode problem domain model.
        count: Number of additional AI-synthesized test cases to request.
        target_ai_cases: Optional override for count (controls generated test count only).
        settings: Application settings. If None, loaded from environment.
        max_attempts: Maximum retries for schema extraction.
        **kwargs: Additional parameters forwarded to LLM client.

    Returns:
        TestGenerationResult: Consolidated test suite with provenance metadata and harness contract.
    """
    cfg = settings or get_settings()
    all_cases: list[TestCase] = []
    notes: list[str] = []

    # 1. Deterministically extract official examples
    for idx, ex in enumerate(problem.examples, 1):
        if ex.input:
            all_cases.append(
                TestCase(
                    id=f"official-{idx}",
                    name=f"Official Example {idx}",
                    category="official_example",
                    input_data=ex.input,
                    expected_output=ex.output,
                    expected_output_status="official",
                    source="official_example",
                    explanation=ex.explanation,
                )
            )

    official_count = len(all_cases)
    requested_cases = target_ai_cases if target_ai_cases is not None else count

    # Fast path for generation-only mode: preserve official examples and
    # the harness contract without constructing a Gemini client or using API quota.
    if requested_cases <= 0:
        notes.append("AI test synthesis skipped; generated code has not been executed.")
        return TestGenerationResult(
            problem_id=problem.problem_id,
            test_cases=all_cases,
            total_cases=len(all_cases),
            official_count=official_count,
            ai_generated_count=0,
            harness_contract=infer_harness_contract(problem),
            notes=notes,
        )

    # 2. Synthesize additional boundary, edge, and adversarial cases using LangChain
    # Separate application-level parameters so they never reach the LLM constructor
    app_params = {"target_ai_cases", "count", "problem", "max_attempts"}
    llm_kwargs = {k: v for k, v in kwargs.items() if k not in app_params}

    client = get_gemini_client(settings=cfg, **llm_kwargs)
    structured_llm: Runnable = client.with_structured_output(_LLMTestOutput)

    constraints_text = (
        "\n".join(f"- {c}" for c in problem.constraints)
        if problem.constraints
        else "No specific constraints provided."
    )
    examples_text = (
        "\n\n".join(f"Input: {ex.input}\nOutput: {ex.output}" for ex in problem.examples if ex.input)
        if problem.examples
        else "No formal examples available."
    )

    prompt_vars = {
        "problem_id": problem.problem_id,
        "title": problem.title,
        "difficulty": problem.difficulty,
        "constraints": constraints_text,
        "examples": examples_text,
        "description": problem.description_text or problem.title,
        "count": requested_cases,
    }

    messages = TEST_GENERATION_PROMPT.format_messages(**prompt_vars)

    ai_cases_added = 0
    for attempt in range(1, max_attempts + 1):
        try:
            raw_output: _LLMTestOutput = structured_llm.invoke(messages)
            notes.extend(raw_output.notes)

            for item in raw_output.test_cases:
                ai_cases_added += 1
                all_cases.append(
                    TestCase(
                        id=f"ai-{ai_cases_added}",
                        name=item.name,
                        category=item.category or "edge_case",
                        input_data=item.input_data,
                        expected_output=item.expected_output,
                        expected_output_status="unverified",  # AI proposals are strictly unverified
                        source="ai_generated",
                        explanation=item.explanation,
                    )
                )
            break

        except Exception as exc:
            logger.warning("Test generation attempt %d/%d failed: %s", attempt, max_attempts, exc)
            if attempt == max_attempts:
                if not all_cases:
                    raise ValueError(f"Test generation failed after {max_attempts} attempts: {exc}") from exc
                else:
                    err_str = str(exc)
                    if "503" in err_str or "UNAVAILABLE" in err_str:
                        reason = "Gemini 503 (temporary service unavailability)"
                    elif "429" in err_str or "RESOURCE_EXHAUSTED" in err_str:
                        reason = "Gemini Rate Limit / Quota Exceeded (429 RESOURCE_EXHAUSTED)"
                    else:
                        reason = f"{exc}"
                    notes.append(f"AI Test Generation: UNAVAILABLE - Reason: {reason}")

    # 3. Derive shared harness contract
    contract = infer_harness_contract(problem)

    return TestGenerationResult(
        problem_id=problem.problem_id,
        test_cases=all_cases,
        total_cases=len(all_cases),
        official_count=official_count,
        ai_generated_count=ai_cases_added,
        harness_contract=contract,
        notes=notes,
    )
