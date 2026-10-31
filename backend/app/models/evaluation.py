"""Pydantic models for differential evaluation, official example verification, and evidence reporting."""

from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.execution import CandidateExecutionReport, ExecutionStatus


class VerificationVerdict(str, Enum):
    """High-level verification assessment verdict for a problem solve attempt."""

    OFFICIAL_EXAMPLES_PASSED = "official_examples_passed"
    OFFICIAL_EXAMPLE_FAILED = "official_example_failed"
    DIFFERENTIAL_AGREEMENT = "differential_agreement"
    DIFFERENTIAL_MISMATCH = "differential_mismatch"
    COMPILATION_ERROR = "compilation_error"
    RUNTIME_ERROR = "runtime_error"
    TIMEOUT = "timeout"
    UNSUPPORTED = "unsupported"
    INCONCLUSIVE = "inconclusive"
    NOT_PERFORMED = "not_performed"


class TestCaseEvaluation(BaseModel):
    """Evaluation result for a single test case comparing baseline, optimized, and expected outputs."""

    __test__ = False
    model_config = ConfigDict(extra="ignore")

    test_case_id: str = Field(..., description="Unique test case identifier.")
    name: str = Field(..., description="Scenario name.")
    category: str = Field(..., description="Scenario category (official_example, boundary, normal, edge_case, adversarial).")
    source: str = Field(..., description="Origin of test case ('official_example' or 'ai_generated').")
    expected_output_status: str = Field(..., description="Provenance level of expected output ('official' or 'unverified').")
    baseline_output: Any = Field(default=None, description="Output returned by the baseline candidate.")
    optimized_output: Any = Field(default=None, description="Output returned by the optimized candidate.")
    expected_output: Any = Field(default=None, description="Expected output value if known.")
    baseline_status: ExecutionStatus | None = Field(default=None, description="Execution status of baseline.")
    optimized_status: ExecutionStatus | None = Field(default=None, description="Execution status of optimized.")
    official_passed: bool | None = Field(
        default=None,
        description="Whether the candidate passed the official expected output (None if not an official example).",
    )
    differential_agreement: bool | None = Field(
        default=None,
        description="Whether baseline and optimized outputs matched (None if both did not succeed).",
    )
    verdict: str = Field(..., description="Summary verdict for this case (e.g. 'passed', 'failed', 'mismatch', 'error').")
    details: str | None = Field(default=None, description="Additional context or failure details.")


class EvaluationSummary(BaseModel):
    """Aggregated verification report summarizing compilation, official tests, and differential checks."""

    __test__ = False
    model_config = ConfigDict(extra="ignore")

    problem_id: int = Field(..., description="LeetCode numeric problem ID.")
    total_test_cases: int = Field(default=0, description="Total number of test cases in the suite.")
    official_cases_evaluated: int = Field(default=0, description="Count of official example cases evaluated.")
    official_cases_passed: int = Field(default=0, description="Count of official example cases passed by candidate.")
    ai_cases_evaluated: int = Field(default=0, description="Count of AI-synthesized cases evaluated.")
    differential_cases_compared: int = Field(default=0, description="Count of test cases where both candidates produced comparable outputs.")
    differential_agreements: int = Field(default=0, description="Count of cases where baseline and optimized outputs agreed.")
    differential_mismatches: int = Field(default=0, description="Count of cases where baseline and optimized outputs differed.")
    compilation_errors: int = Field(default=0, description="Number of candidate compilation failures.")
    runtime_errors: int = Field(default=0, description="Number of test case runtime exceptions or aborts.")
    timeouts: int = Field(default=0, description="Number of test case execution timeouts.")
    overall_verdict: VerificationVerdict = Field(..., description="Top-level verification assessment verdict.")
    confidence_assessment: str = Field(..., description="Human-readable explanation of verification evidence level.")
    baseline_report: CandidateExecutionReport | None = Field(default=None, description="Baseline execution report.")
    optimized_report: CandidateExecutionReport | None = Field(default=None, description="Optimized execution report.")
    case_evaluations: list[TestCaseEvaluation] = Field(
        default_factory=list,
        description="Detailed evaluations for each test case.",
    )
    execution_backend: str | None = Field(
        default=None,
        description="Execution backend used ('local', 'judge0', or None).",
    )
    notes: list[str] = Field(default_factory=list, description="Observations, warnings, or unsupported flags.")
