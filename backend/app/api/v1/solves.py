"""Solve job execution, polling, and SSE streaming endpoints for v1 API."""

import asyncio
from collections.abc import AsyncGenerator
import logging
from fastapi import APIRouter, Depends, HTTPException, Path, status
from fastapi.responses import StreamingResponse

from app.api.exceptions import ConcurrencyLimitExceededError
from app.api.jobs import JobManager, get_job_manager
from app.api.schemas import (
    SolveJobCreateRequest,
    SolveJobCreateResponse,
    SolveJobStatusResponse,
)
from app.config import Settings, get_settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/solves", tags=["Solves"])


@router.post(
    "",
    response_model=SolveJobCreateResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Dispatch an asynchronous problem solving job",
    responses={
        202: {"description": "Solve job accepted and started in background."},
        400: {"description": "Invalid input parameters or exceeds repair budget."},
        403: {"description": "Execution is disabled by default for security."},
        429: {"description": "Server concurrency limit exceeded."},
    },
)
async def create_solve_job(
    request: SolveJobCreateRequest,
    job_manager: JobManager = Depends(get_job_manager),
    settings: Settings = Depends(get_settings),
) -> SolveJobCreateResponse:
    """Create a new problem solving job and execute the LangGraph workflow in the background.

    Enforces execution security gates, repair budget bounds, and concurrency limits.
    Returns the unique `job_id` and initial `pending` status immediately upon acceptance.
    """
    # 1. Execution Security Gate
    if not settings.enable_code_execution:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "Code execution is disabled by default for security. "
                "Set ENABLE_CODE_EXECUTION=true in backend environment or .env file to enable. "
                "Public deployment is strictly prohibited without containerized sandboxing."
            ),
        )

    # 2. Input Validation
    if request.problem_id <= 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="problem_id must be a positive integer.")

    # 3. Server-Authoritative Repair Budget
    if request.max_repairs > settings.max_repair_budget:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Requested max_repairs ({request.max_repairs}) exceeds server maximum repair budget ({settings.max_repair_budget}).",
        )

    # 4. Concurrency-Bounded Job Dispatch
    try:
        job = await job_manager.create_job(
            problem_id=request.problem_id,
            max_repairs=request.max_repairs,
        )
    except ConcurrencyLimitExceededError as exc:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(exc),
        )

    return SolveJobCreateResponse(
        job_id=job.job_id,
        problem_id=job.problem_id,
        status=job.status,
        created_at=job.created_at,
    )


@router.get(
    "/{job_id}",
    response_model=SolveJobStatusResponse,
    summary="Poll status and results for a solve job",
    responses={
        200: {"description": "Current status and generated results."},
        404: {"description": "Job not found."},
    },
)
async def get_solve_job_status(
    job_id: str = Path(..., description="UUID identifier of the solve job"),
    job_manager: JobManager = Depends(get_job_manager),
) -> SolveJobStatusResponse:
    """Retrieve current lifecycle status, stage, solution candidates, evaluation report, and repair history."""
    job = await job_manager.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Solve job '{job_id}' not found.")
    return job.to_status_response()


@router.get(
    "/{job_id}/events",
    summary="Stream real-time workflow stage events via Server-Sent Events (SSE)",
    responses={
        200: {
            "description": "SSE event stream of workflow stage transitions.",
            "content": {"text/event-stream": {}},
        },
        404: {"description": "Job not found."},
    },
)
async def stream_solve_job_events(
    job_id: str = Path(..., description="UUID identifier of the solve job"),
    job_manager: JobManager = Depends(get_job_manager),
) -> StreamingResponse:
    """Stream real-time stage events (SSE) for a solve job.

    Replays any historical events for late-joining clients, then streams
    live stage transitions until the workflow terminates.
    """
    job = await job_manager.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Solve job '{job_id}' not found.")

    async def event_generator() -> AsyncGenerator[str, None]:
        async for event in job_manager.subscribe_events(job_id):
            yield f"data: {event.model_dump_json()}\n\n"
            # Yield control back to event loop
            await asyncio.sleep(0.01)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Content-Type": "text/event-stream",
            "X-Accel-Buffering": "no",
        },
    )
