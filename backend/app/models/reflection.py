"""Pydantic domain models for failure diagnosis, LLM reflection, and repair history tracking."""

from enum import Enum
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class FailureType(str, Enum):
    """Categorized root cause of an execution or evaluation failure."""

    COMPILATION_ERROR = "compilation_error"
    RUNTIME_ERROR = "runtime_error"
    TIMEOUT = "timeout"
    OFFICIAL_EXAMPLE_MISMATCH = "official_example_mismatch"
    DIFFERENTIAL_MISMATCH = "differential_mismatch"
    UNSUPPORTED = "unsupported"
    NONE = "none"


class FailureDiagnostic(BaseModel):
    """Structured evidence identifying the failing candidate and observed error."""

    model_config = ConfigDict(extra="ignore")

    failure_type: FailureType = Field(..., description="Categorized failure classification.")
    candidate_type: Literal["optimized", "brute_force", "both", "none"] = Field(
        ...,
        description="Candidate target responsible for or affected by the failure.",
    )
    compiler_error: str | None = Field(default=None, description="Compiler diagnostic output if compilation failed.")
    runtime_error: str | None = Field(default=None, description="Runtime error or stderr if execution aborted.")
    test_case_id: str | None = Field(default=None, description="Identifier of the failing test case.")
    failing_input: str | None = Field(default=None, description="Normalized string representation of the failing test input.")
    expected_output: str | None = Field(default=None, description="Expected output value from official ground truth.")
    actual_output: str | None = Field(default=None, description="Actual output value produced by the failing candidate.")
    differential_output: str | None = Field(
        default=None,
        description="Output from the alternative candidate in a differential mismatch.",
    )
    explanation: str | None = Field(default=None, description="Human-readable summary of the diagnostic finding.")
    is_repairable: bool = Field(
        default=True,
        description="Whether this failure type can be reasonably addressed by code reflection.",
    )


class ReflectionResult(BaseModel):
    """Structured response from the LLM reflection agent diagnosing and repairing a failure."""

    model_config = ConfigDict(extra="ignore")

    root_cause_analysis: str = Field(
        ...,
        description="Detailed explanation of why the original code failed or produced incorrect output.",
    )
    proposed_fix: str = Field(
        ...,
        description="Algorithmic or syntactical strategy employed to correct the failure.",
    )
    corrected_code: str = Field(
        ...,
        description="Complete C++17 implementation matching the official LeetCode signature without markdown fences.",
    )
    confidence: str = Field(
        ...,
        description="LLM's qualitative assessment of fix completeness (e.g. 'high', 'medium', 'tentative').",
    )

    @field_validator("root_cause_analysis", "proposed_fix", "confidence")
    @classmethod
    def validate_non_empty_text(cls, v: str) -> str:
        """Ensure textual reflection fields are not blank."""
        if not v or not v.strip():
            raise ValueError("Field cannot be empty or whitespace.")
        return v.strip()

    @field_validator("corrected_code")
    @classmethod
    def validate_and_clean_cpp_code(cls, v: str) -> str:
        """Validate C++ code structure, strip markdown fences, and disallow main()."""
        if not v or not v.strip():
            raise ValueError("Corrected C++ code cannot be empty.")

        cleaned = v.strip()
        cleaned = re.sub(r"^```(?:cpp|c\+\+|cc)?\s*\n", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\n```\s*$", "", cleaned)
        cleaned = cleaned.strip()

        if not cleaned:
            raise ValueError("Corrected C++ code cannot be empty after stripping code fences.")

        if "```" in cleaned:
            raise ValueError("Corrected C++ code must not contain markdown code fences.")

        if "class Solution" not in cleaned:
            raise ValueError("Corrected C++ code must define 'class Solution'.")

        if re.search(r"\bint\s+main\s*\(", cleaned):
            raise ValueError("Corrected C++ code must not contain a standalone 'main()' function.")

        return cleaned


class RepairAttempt(BaseModel):
    """Audit record capturing a single self-repair iteration."""

    model_config = ConfigDict(extra="ignore")

    attempt_number: int = Field(..., description="1-based index of this repair iteration.")
    candidate_type: Literal["optimized", "brute_force"] = Field(
        ...,
        description="Candidate target that was subjected to repair.",
    )
    failure_type: FailureType = Field(..., description="Failure category that triggered this repair.")
    original_code: str = Field(..., description="C++ code before this repair iteration.")
    corrected_code: str | None = Field(default=None, description="C++ code produced by reflection, if successful.")
    reflection_analysis: str | None = Field(default=None, description="Summary of root cause diagnosis.")
    generation_status: Literal["success", "failed", "rejected", "identical_code"] = Field(
        ...,
        description="Outcome of the reflection code generation stage.",
    )
    evaluation_verdict: str | None = Field(
        default=None,
        description="Evaluation verdict after re-evaluating the corrected candidate.",
    )
    evaluation_summary: str | None = Field(
        default=None,
        description="High-level text summary of the re-evaluation outcome.",
    )
    official_cases_passed: int | None = Field(default=None, description="Official tests passed after this repair.")
    official_cases_evaluated: int | None = Field(default=None, description="Total official tests evaluated.")
    differential_agreements: int | None = Field(default=None, description="Differential agreements observed.")
    is_improvement: bool | None = Field(default=None, description="Whether this repair improved test results.")
    is_regression: bool | None = Field(default=None, description="Whether this repair caused passing tests to fail.")


class RepairHistory(BaseModel):
    """Aggregated tracking of all repair attempts within a workflow execution."""

    model_config = ConfigDict(extra="ignore")

    attempts: list[RepairAttempt] = Field(default_factory=list, description="Ordered list of repair attempts.")
    total_attempts: int = Field(default=0, description="Total repair attempts initiated.")
    successful_repairs: int = Field(default=0, description="Count of repairs that yielded improved verification.")
    failed_repairs: int = Field(default=0, description="Count of repairs that failed generation or evaluation.")
    budget_exhausted: bool = Field(default=False, description="Whether the max repair attempt limit was reached.")
    best_candidate_code: str | None = Field(default=None, description="Best evaluated candidate code.")
    best_verdict: str | None = Field(default=None, description="Best evaluation verdict achieved across iterations.")
