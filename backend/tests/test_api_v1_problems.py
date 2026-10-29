"""Tests for /api/v1/problems/{problem_id} endpoint."""

from unittest.mock import patch
from fastapi.testclient import TestClient

from app.leetcode.exceptions import (
    LeetCodeNetworkError,
    LeetCodeRateLimitError,
    LeetCodeServiceUnavailableError,
    LeetCodeTimeoutError,
    ProblemAccessRestrictedError,
    ProblemNotFoundError,
    ProblemParseError,
)
from app.leetcode.schemas import LeetCodeProblem
from app.main import app

client = TestClient(app)


def _sample_problem() -> LeetCodeProblem:
    return LeetCodeProblem(
        problem_id=1,
        slug="two-sum",
        title="Two Sum",
        difficulty="Easy",
        content="Given an array of integers nums and an integer target...",
        constraints=["2 <= nums.length <= 10^4"],
        examples=[],
        cpp_starter_code="class Solution {\npublic:\n    vector<int> twoSum(vector<int>& nums, int target) {\n        \n    }\n};",
    )


def test_get_problem_success() -> None:
    """Verify that a valid problem ID returns 200 and serialized problem schema."""
    sample = _sample_problem()
    with patch("app.api.v1.problems.get_problem", return_value=sample):
        response = client.get("/api/v1/problems/1")

    assert response.status_code == 200
    data = response.json()
    assert data["problem_id"] == 1
    assert data["slug"] == "two-sum"
    assert data["title"] == "Two Sum"
    assert data["difficulty"] == "Easy"


def test_get_problem_invalid_id_returns_400() -> None:
    """Verify that non-positive problem IDs return HTTP 400 or 422."""
    response = client.get("/api/v1/problems/0")
    assert response.status_code in (400, 422)

    response_neg = client.get("/api/v1/problems/-5")
    assert response_neg.status_code in (400, 422)


def test_get_problem_not_found_returns_404() -> None:
    """Verify that a missing problem returns HTTP 404."""
    with patch("app.api.v1.problems.get_problem", side_effect=ProblemNotFoundError("Problem 999999 not found")):
        response = client.get("/api/v1/problems/999999")

    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


def test_get_problem_premium_restricted_returns_403() -> None:
    """Verify that a premium/restricted problem returns HTTP 403."""
    with patch(
        "app.api.v1.problems.get_problem",
        side_effect=ProblemAccessRestrictedError("Premium only"),
    ):
        response = client.get("/api/v1/problems/250")

    assert response.status_code == 403
    assert "restricted" in response.json()["detail"].lower()


def test_get_problem_rate_limit_returns_429() -> None:
    """Verify that LeetCode rate limit returns HTTP 429."""
    with patch(
        "app.api.v1.problems.get_problem",
        side_effect=LeetCodeRateLimitError("Rate limit exceeded"),
    ):
        response = client.get("/api/v1/problems/1")

    assert response.status_code == 429
    assert "rate limit" in response.json()["detail"].lower()


def test_get_problem_upstream_error_returns_502() -> None:
    """Verify that unexpected upstream errors return HTTP 502."""
    with patch("app.api.v1.problems.get_problem", side_effect=RuntimeError("Connection reset")):
        response = client.get("/api/v1/problems/1")

    assert response.status_code == 502
    assert "failed to retrieve" in response.json()["detail"].lower()


def test_get_problem_timeout_returns_504() -> None:
    """Verify that network timeout returns HTTP 504."""
    with patch(
        "app.api.v1.problems.get_problem",
        side_effect=LeetCodeTimeoutError("Request to LeetCode timed out."),
    ):
        response = client.get("/api/v1/problems/1")

    assert response.status_code == 504
    assert "timed out" in response.json()["detail"].lower()


def test_get_problem_network_error_returns_502() -> None:
    """Verify that low-level network connection error returns HTTP 502."""
    with patch(
        "app.api.v1.problems.get_problem",
        side_effect=LeetCodeNetworkError("Connection reset by peer"),
    ):
        response = client.get("/api/v1/problems/1")

    assert response.status_code == 502
    assert "network error" in response.json()["detail"].lower()


def test_get_problem_service_unavailable_returns_503() -> None:
    """Verify that upstream 503 or Cloudflare challenge returns HTTP 503."""
    with patch(
        "app.api.v1.problems.get_problem",
        side_effect=LeetCodeServiceUnavailableError("LeetCode anti-bot challenge", status_code=503),
    ):
        response = client.get("/api/v1/problems/1")

    assert response.status_code == 503
    assert "unavailable" in response.json()["detail"].lower()


def test_get_problem_parse_error_returns_502() -> None:
    """Verify that malformed GraphQL responses return HTTP 502."""
    with patch(
        "app.api.v1.problems.get_problem",
        side_effect=ProblemParseError("Invalid JSON structure"),
    ):
        response = client.get("/api/v1/problems/1")

    assert response.status_code == 502
    assert "failed to parse" in response.json()["detail"].lower()
