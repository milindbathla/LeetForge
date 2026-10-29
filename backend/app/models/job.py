"""Domain model for asynchronous problem solving jobs."""

from datetime import datetime, timezone
from typing import Any

from app.api.schemas import SolveJobStatusResponse, StageEvent
from app.leetcode.schemas import LeetCodeProblem
from app.models.evaluation import EvaluationSummary
from app.models.reflection import RepairAttempt
from app.models.solution import SolutionGenerationResult
from app.models.test_case import TestGenerationResult


def _utc_now_iso() -> str:
    """Return the current UTC timestamp formatted as ISO 8601 string."""
    return datetime.now(timezone.utc).isoformat()


class JobRecord:
    """Record tracking an asynchronous problem-solving job."""

    def __init__(
        self,
        job_id: str,
        problem_id: int,
        max_repairs: int = 3,
        max_events: int = 100,
        status: str = "pending",
        current_stage: str = "pending",
        created_at: str | None = None,
        updated_at: str | None = None,
    ) -> None:
        self.job_id: str = job_id
        self.problem_id: int = problem_id
        self.max_repairs: int = max_repairs
        self.max_events: int = max_events
        self.status: str = status
        self.current_stage: str = current_stage
        self.created_at: str = created_at or _utc_now_iso()
        self.updated_at: str = updated_at or self.created_at

        # State payloads
        self.problem: LeetCodeProblem | None = None
        self.solutions: SolutionGenerationResult | None = None
        self.test_generation: TestGenerationResult | None = None
        self.evaluation: EvaluationSummary | None = None
        self.repair_attempts: int = 0
        self.repair_status: str = "not_needed"
        self.repair_history: list[RepairAttempt] = []
        self.warnings: list[str] = []
        self.error: str | None = None
        self.error_category: str | None = None
        self.failed_stage: str | None = None

        # Event stream log
        self.events: list[StageEvent] = []

    def update_timestamp(self) -> None:
        """Refresh the updated_at timestamp."""
        self.updated_at = _utc_now_iso()

    def to_status_response(self) -> SolveJobStatusResponse:
        """Convert job state to API status response schema."""
        return SolveJobStatusResponse(
            job_id=self.job_id,
            problem_id=self.problem_id,
            status=self.status,
            current_stage=self.current_stage,
            created_at=self.created_at,
            updated_at=self.updated_at,
            problem=self.problem,
            solutions=self.solutions,
            test_generation=self.test_generation,
            evaluation=self.evaluation,
            repair_attempts=self.repair_attempts,
            repair_status=self.repair_status,
            repair_history=self.repair_history,
            warnings=self.warnings,
            error=self.error,
            error_category=self.error_category,
            failed_stage=self.failed_stage,
        )

    def to_dict(self) -> dict[str, Any]:
        """Serialize job record to JSON-compatible dictionary."""
        return {
            "job_id": self.job_id,
            "problem_id": self.problem_id,
            "status": self.status,
            "current_stage": self.current_stage,
            "max_repairs": self.max_repairs,
            "max_events": self.max_events,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "problem": self.problem.model_dump(mode="json") if self.problem else None,
            "solutions": self.solutions.model_dump(mode="json") if self.solutions else None,
            "test_generation": (
                self.test_generation.model_dump(mode="json") if self.test_generation else None
            ),
            "evaluation": self.evaluation.model_dump(mode="json") if self.evaluation else None,
            "repair_attempts": self.repair_attempts,
            "repair_status": self.repair_status,
            "repair_history": [r.model_dump(mode="json") for r in self.repair_history],
            "warnings": list(self.warnings),
            "error": self.error,
            "error_category": self.error_category,
            "failed_stage": self.failed_stage,
        }

    @classmethod
    def from_dict(
        cls,
        data: dict[str, Any],
        events: list[StageEvent] | None = None,
    ) -> "JobRecord":
        """Construct JobRecord from serialized dictionary and events list."""
        record = cls(
            job_id=str(data["job_id"]),
            problem_id=int(data["problem_id"]),
            max_repairs=int(data.get("max_repairs", 3)),
            max_events=int(data.get("max_events", 100)),
        )
        record.status = str(data.get("status", "pending"))
        record.current_stage = str(data.get("current_stage", "pending"))
        record.created_at = str(data.get("created_at", record.created_at))
        record.updated_at = str(data.get("updated_at", record.updated_at))

        if data.get("problem"):
            record.problem = LeetCodeProblem.model_validate(data["problem"])
        if data.get("solutions"):
            record.solutions = SolutionGenerationResult.model_validate(data["solutions"])
        if data.get("test_generation"):
            record.test_generation = TestGenerationResult.model_validate(data["test_generation"])
        if data.get("evaluation"):
            record.evaluation = EvaluationSummary.model_validate(data["evaluation"])

        record.repair_attempts = int(data.get("repair_attempts", 0))
        record.repair_status = str(data.get("repair_status", "not_needed"))
        if data.get("repair_history"):
            record.repair_history = [
                RepairAttempt.model_validate(r) for r in data["repair_history"]
            ]
        record.warnings = list(data.get("warnings") or [])
        record.error = data.get("error")
        record.error_category = data.get("error_category")
        record.failed_stage = data.get("failed_stage")

        if events:
            record.events = list(events)
        return record
