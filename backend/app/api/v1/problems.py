"""Problem metadata endpoints for v1 API."""

import logging
from fastapi import APIRouter, HTTPException, Path

from app.leetcode.client import get_problem
from app.leetcode.exceptions import (
    InvalidProblemIDError,
    LeetCodeRateLimitError,
    ProblemAccessRestrictedError,
    ProblemNotFoundError,
)
from app.leetcode.schemas import LeetCodeProblem

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/problems", tags=["Problems"])


@router.get(
    "/{problem_id}",
    response_model=LeetCodeProblem,
    summary="Retrieve LeetCode problem details by ID",
    responses={
        200: {"description": "Problem metadata retrieved successfully."},
        400: {"description": "Invalid problem ID provided."},
        403: {"description": "Problem is premium-only or access restricted."},
        404: {"description": "Problem not found."},
        429: {"description": "LeetCode rate limit exceeded."},
        502: {"description": "Upstream LeetCode communication failure."},
    },
)
async def get_problem_details(
    problem_id: int = Path(..., gt=0, description="Numeric LeetCode problem ID (e.g. 1)"),
) -> LeetCodeProblem:
    """Fetch and normalize LeetCode problem metadata by numeric ID.

    Retrieves problem title, slug, difficulty, description content, constraints,
    examples, and official C++ starter code.
    """
    if problem_id <= 0:
        raise HTTPException(status_code=400, detail="Problem ID must be a positive integer.")

    try:
        problem = get_problem(problem_id)
        return problem
    except InvalidProblemIDError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ProblemNotFoundError as exc:
        raise HTTPException(status_code=404, detail=f"Problem #{problem_id} was not found on LeetCode.") from exc
    except ProblemAccessRestrictedError as exc:
        raise HTTPException(
            status_code=403,
            detail=f"Problem #{problem_id} is premium-only or access is restricted.",
        ) from exc
    except LeetCodeRateLimitError as exc:
        raise HTTPException(
            status_code=429,
            detail="LeetCode API rate limit exceeded. Please retry after a brief cooldown.",
        ) from exc
    except Exception as exc:
        logger.warning("Error fetching LeetCode problem #%s: %s", problem_id, exc)
        raise HTTPException(
            status_code=502,
            detail=f"Failed to retrieve problem #{problem_id} from LeetCode: {exc}",
        ) from exc
