"""Pydantic models for C++ compilation and raw binary execution results."""

from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, computed_field


class CompilationResult(BaseModel):
    """Structured result of a C++ source compilation attempt."""

    model_config = ConfigDict(extra="ignore")

    success: bool = Field(..., description="Whether the C++ compiler exited successfully (code 0).")
    return_code: int = Field(..., description="Process exit code from the compiler.")
    stdout: str = Field(default="", description="Captured standard output from the compiler.")
    stderr: str = Field(default="", description="Captured standard error and diagnostic messages.")
    duration_ms: float = Field(default=0.0, description="Total compilation time in milliseconds.")
    timed_out: bool = Field(default=False, description="Whether compilation was aborted due to timeout.")
    binary_path: str | None = Field(default=None, description="Path to generated executable if successful.")
    error_message: str | None = Field(default=None, description="Sanitized summary of any compilation error.")


class ExecutionStatus(str, Enum):
    """Result status for a single test case execution against a compiled binary."""

    SUCCESS = "success"
    RUNTIME_ERROR = "runtime_error"
    TIMEOUT = "timeout"
    OUTPUT_LIMIT_EXCEEDED = "output_limit_exceeded"
    INVALID_INPUT = "invalid_input"
    UNSUPPORTED = "unsupported"


class ExecutionResult(BaseModel):
    """Execution telemetry and output for a single test case."""

    __test__ = False
    model_config = ConfigDict(extra="ignore")

    test_case_id: str = Field(..., description="ID of the test case executed.")
    status: ExecutionStatus = Field(..., description="Categorized status of binary execution.")
    stdout: str = Field(default="", description="Raw standard output from the binary.")
    stderr: str = Field(default="", description="Raw standard error from the binary.")
    return_code: int = Field(default=0, description="Process return code.")
    execution_time_ms: float = Field(default=0.0, description="Wall-clock execution duration in milliseconds.")
    timed_out: bool = Field(default=False, description="Whether the run exceeded the execution time limit.")
    parsed_output: Any = Field(default=None, description="Deserialized JSON output value produced by the method.")
    raw_output: str | None = Field(default=None, description="Cleaned string representation of returned output.")
    error_message: str | None = Field(default=None, description="Diagnostic error details if execution failed.")


class CandidateExecutionReport(BaseModel):
    """Consolidated execution output for a single candidate (brute force or optimized)."""

    __test__ = False
    model_config = ConfigDict(extra="ignore")

    candidate_type: Literal["brute_force", "optimized"] = Field(..., description="Candidate strategy identifier.")
    compilation: CompilationResult = Field(..., description="Compilation stage telemetry.")
    test_results: list[ExecutionResult] = Field(
        default_factory=list,
        description="List of individual test execution outcomes.",
    )
    overall_status: str = Field(
        ...,
        description="Overall candidate run status (e.g. 'compiled_and_executed', 'compilation_failed').",
    )

    @computed_field  # type: ignore[prop-decorator]
    @property
    def compiled(self) -> bool:
        """Whether the candidate compiled successfully."""
        return self.compilation.success

    @computed_field  # type: ignore[prop-decorator]
    @property
    def compiler_output(self) -> str | None:
        """Diagnostic compiler output or error message if available."""
        return self.compilation.stderr or self.compilation.stdout or self.compilation.error_message or None
