"""Pydantic schemas for the LeetForge REST API."""

from datetime import datetime, timezone
from typing import Any
from pydantic import BaseModel, Field

from app.leetcode.schemas import LeetCodeProblem
from app.models.evaluation import EvaluationSummary
from app.models.reflection import RepairAttempt
from app.models.solution import SolutionGenerationResult
from app.models.test_case import TestGenerationResult


class HealthResponse(BaseModel):
    """Schema for service health status."""

    status: str = Field(default="healthy", description="Health status indicator.")
    service: str = Field(default="LeetForge Backend", description="Service name.")
    version: str = Field(default="0.1.0", description="API version.")


class SolveJobCreateRequest(BaseModel):
    """Payload for submitting a new LeetCode problem solve job."""

    problem_id: int = Field(
        ...,
        gt=0,
        description="Numeric LeetCode problem ID (must be a positive integer).",
        examples=[1],
    )
    max_repairs: int = Field(
        default=3,
        ge=0,
        le=3,
        description="Maximum self-repair attempts allowed in the reflection loop (0 to 3; 0 disables self-repair).",
        examples=[3],
    )


class SolveJobCreateResponse(BaseModel):
    """Response returned upon successful job creation."""

    job_id: str = Field(..., description="Unique UUID identifier for the created solve job.")
    problem_id: int = Field(..., description="Numeric LeetCode problem ID.")
    status: str = Field(default="pending", description="Initial lifecycle status.")
    created_at: str = Field(..., description="ISO 8601 UTC creation timestamp.")


class StageEvent(BaseModel):
    """Individual workflow stage transition event for Server-Sent Events (SSE)."""

    job_id: str = Field(..., description="UUID of the solve job.")
    stage: str = Field(..., description="Current graph node or workflow stage.")
    event: str = Field(
        ...,
        description="Event classification (e.g. 'stage_started', 'stage_completed', 'job_completed', 'job_failed').",
    )
    message: str = Field(..., description="Human-readable event summary.")
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(),
        description="Event generation timestamp.",
    )
    data: dict[str, Any] | None = Field(
        default=None,
        description="Optional structured metadata associated with this stage transition.",
    )


class SolveJobStatusResponse(BaseModel):
    """Comprehensive status and result representation for a solve job."""

    job_id: str = Field(..., description="UUID of the solve job.")
    problem_id: int = Field(..., description="Numeric LeetCode problem ID.")
    status: str = Field(
        ...,
        description="Workflow outcome status ('pending', 'running', 'completed', 'failed', 'unsupported', 'inconclusive').",
    )
    current_stage: str = Field(
        ...,
        description="Current stage ('pending', 'fetch_problem', 'generate_solutions', 'generate_tests', 'evaluate_candidates', 'analyze_failure', 'reflect_and_repair', 'finalize_result').",
    )
    created_at: str = Field(..., description="Creation timestamp in ISO 8601 format.")
    updated_at: str = Field(..., description="Last update timestamp in ISO 8601 format.")
    problem: LeetCodeProblem | None = Field(default=None, description="Fetched LeetCode problem details.")
    solutions: SolutionGenerationResult | None = Field(
        default=None,
        description="Generated baseline and optimized C++17 solution candidates.",
    )
    test_generation: TestGenerationResult | None = Field(
        default=None,
        description="Generated and official test cases with execution contract.",
    )
    evaluation: EvaluationSummary | None = Field(
        default=None,
        description="Execution and differential evaluation summary.",
    )
    repair_attempts: int = Field(default=0, description="Total reflection repair iterations executed.")
    repair_status: str = Field(
        default="not_needed",
        description="Self-repair status ('not_needed', 'disabled', 'in_progress', 'improved', 'budget_exhausted', 'failed', 'halted_identical_code', 'halted_regression').",
    )
    repair_history: list[RepairAttempt] = Field(
        default_factory=list,
        description="Chronological log of repair attempts.",
    )
    warnings: list[str] = Field(
        default_factory=list,
        description="Non-fatal warnings accumulated across workflow stages.",
    )
    error: str | None = Field(
        default=None,
        description="Fatal error message if the workflow failed.",
    )
    error_category: str | None = Field(
        default=None,
        description="Categorized error classification (e.g. GEMINI_QUOTA_EXCEEDED).",
    )
    failed_stage: str | None = Field(
        default=None,
        description="Identifier of the workflow stage where failure originated.",
    )
