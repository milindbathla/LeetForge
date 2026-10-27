"""Domain models for algorithmic solutions, test cases, execution, and evaluation."""

from app.models.evaluation import EvaluationSummary, TestCaseEvaluation, VerificationVerdict
from app.models.execution import (
    CandidateExecutionReport,
    CompilationResult,
    ExecutionResult,
    ExecutionStatus,
)
from app.models.reflection import (
    FailureDiagnostic,
    FailureType,
    ReflectionResult,
    RepairAttempt,
    RepairHistory,
)
from app.models.solution import AlgorithmSolution, SolutionGenerationResult
from app.models.test_case import (
    ComparisonStrategy,
    HarnessContract,
    TestCase,
    TestGenerationResult,
)

__all__ = [
    "AlgorithmSolution",
    "SolutionGenerationResult",
    "TestCase",
    "TestGenerationResult",
    "HarnessContract",
    "ComparisonStrategy",
    "CompilationResult",
    "ExecutionResult",
    "ExecutionStatus",
    "CandidateExecutionReport",
    "EvaluationSummary",
    "TestCaseEvaluation",
    "VerificationVerdict",
    "FailureDiagnostic",
    "FailureType",
    "ReflectionResult",
    "RepairAttempt",
    "RepairHistory",
]

