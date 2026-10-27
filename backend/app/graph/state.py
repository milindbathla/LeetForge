"""Typed graph state and serialization definitions for LeetForge LangGraph workflow."""

import operator
from typing import Annotated, Any, Literal, TypedDict

from app.leetcode.schemas import LeetCodeProblem
from app.models.evaluation import EvaluationSummary
from app.models.reflection import FailureDiagnostic, RepairAttempt
from app.models.solution import SolutionGenerationResult
from app.models.test_case import TestGenerationResult

WorkflowStatus = Literal[
    "pending",
    "running",
    "completed",
    "failed",
    "unsupported",
    "inconclusive",
]

WorkflowStage = Literal[
    "init",
    "fetch_problem",
    "generate_solutions",
    "generate_tests",
    "evaluate_candidates",
    "analyze_failure",
    "reflect_and_repair",
    "finalize_result",
]


class LeetForgeState(TypedDict, total=False):
    """Shared mutable workflow state for LeetForge LangGraph execution."""

    problem_id: int
    problem: LeetCodeProblem | None
    solutions: SolutionGenerationResult | None
    test_generation: TestGenerationResult | None
    evaluation: EvaluationSummary | None
    status: str
    current_stage: str
    error: str | None
    error_category: str | None
    failed_stage: str | None
    warnings: Annotated[list[str], operator.add]

    # Phase 6: Reflection and Automated Self-Correction State
    failure_diagnostic: FailureDiagnostic | None
    repair_history: list[RepairAttempt]
    repair_attempts: int
    max_repair_attempts: int
    current_repair_target: str | None
    repair_status: str
    best_solution_code: str | None
    best_evaluation: EvaluationSummary | None


def create_initial_state(problem_id: int, max_repair_attempts: int = 3) -> LeetForgeState:
    """Instantiate a valid initial workflow state for a given LeetCode problem ID.

    Args:
        problem_id: Validated numeric LeetCode problem identifier.
        max_repair_attempts: Maximum permitted self-repair iterations.

    Returns:
        LeetForgeState: Initialized state dictionary ready for graph execution.
    """
    return {
        "problem_id": problem_id,
        "problem": None,
        "solutions": None,
        "test_generation": None,
        "evaluation": None,
        "status": "pending",
        "current_stage": "init",
        "error": None,
        "error_category": None,
        "failed_stage": None,
        "warnings": [],
        "failure_diagnostic": None,
        "repair_history": [],
        "repair_attempts": 0,
        "max_repair_attempts": max_repair_attempts,
        "current_repair_target": None,
        "repair_status": "not_needed",
        "best_solution_code": None,
        "best_evaluation": None,
    }


def serialize_graph_state(state: LeetForgeState) -> dict[str, Any]:
    """Serialize graph state to a JSON-serializable dictionary without leaking secrets.

    Args:
        state: Active LeetForgeState dictionary.

    Returns:
        dict[str, Any]: JSON-safe dictionary representation of state.
    """
    serialized: dict[str, Any] = {
        "problem_id": state.get("problem_id"),
        "status": state.get("status"),
        "current_stage": state.get("current_stage"),
        "error": state.get("error"),
        "error_category": state.get("error_category"),
        "failed_stage": state.get("failed_stage"),
        "warnings": list(state.get("warnings") or []),
        "repair_attempts": state.get("repair_attempts", 0),
        "max_repair_attempts": state.get("max_repair_attempts", 3),
        "current_repair_target": state.get("current_repair_target"),
        "repair_status": state.get("repair_status", "not_needed"),
    }

    problem = state.get("problem")
    if problem is not None:
        serialized["problem"] = problem.model_dump(mode="json")
    else:
        serialized["problem"] = None

    solutions = state.get("solutions")
    if solutions is not None:
        serialized["solutions"] = solutions.model_dump(mode="json")
    else:
        serialized["solutions"] = None

    test_generation = state.get("test_generation")
    if test_generation is not None:
        serialized["test_generation"] = test_generation.model_dump(mode="json")
    else:
        serialized["test_generation"] = None

    evaluation = state.get("evaluation")
    if evaluation is not None:
        serialized["evaluation"] = evaluation.model_dump(mode="json")
    else:
        serialized["evaluation"] = None

    diag = state.get("failure_diagnostic")
    if diag is not None:
        serialized["failure_diagnostic"] = diag.model_dump(mode="json")
    else:
        serialized["failure_diagnostic"] = None

    repairs = state.get("repair_history")
    if repairs:
        serialized["repair_history"] = [r.model_dump(mode="json") for r in repairs]
    else:
        serialized["repair_history"] = []

    return serialized
