"""Tests for LeetCode API client with mocks and simulated network conditions."""

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import httpx
import pytest

from app.leetcode.client import LeetCodeClient, get_problem, get_problem_slug
from app.leetcode.exceptions import (
    InvalidProblemIDError,
    LeetCodeAPIError,
    LeetCodeRateLimitError,
    LeetCodeTimeoutError,
    ProblemAccessRestrictedError,
    ProblemNotFoundError,
    ProblemParseError,
)

FIXTURES_DIR = Path(__file__).parent / "fixtures" / "leetcode"


def _load_fixture(filename: str) -> dict:
    """Helper to load a JSON fixture file."""
    with open(FIXTURES_DIR / filename, encoding="utf-8") as f:
        return json.load(f)


def test_get_problem_slug_invalid_id_raises() -> None:
    """Verify invalid problem IDs raise InvalidProblemIDError."""
    client = LeetCodeClient()

    with pytest.raises(InvalidProblemIDError):
        client.get_problem_slug(0)

    with pytest.raises(InvalidProblemIDError):
        client.get_problem_slug(-10)

    with pytest.raises(InvalidProblemIDError):
        client.get_problem_slug("one")  # type: ignore


def test_get_problem_slug_from_cache() -> None:
    """Verify get_problem_slug returns cached value without HTTP calls."""
    client = LeetCodeClient()
    client._id_to_slug_cache[42] = "trapping-rain-water"

    slug = client.get_problem_slug(42)
    assert slug == "trapping-rain-water"


def test_get_problem_slug_refreshes_index() -> None:
    """Verify get_problem_slug fetches /api/problems/all/ when cache is uninitialized."""
    mock_all_response = {
        "stat_status_pairs": [
            {
                "stat": {
                    "frontend_question_id": 1,
                    "question__title_slug": "two-sum",
                }
            },
            {
                "stat": {
                    "frontend_question_id": 20,
                    "question__title_slug": "valid-parentheses",
                }
            },
        ]
    }

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/problems/all/":
            return httpx.Response(200, json=mock_all_response)
        return httpx.Response(404)

    client = LeetCodeClient(transport=httpx.MockTransport(handler))
    slug = client.get_problem_slug(1)

    assert slug == "two-sum"
    assert client.get_problem_slug(20) == "valid-parentheses"


def test_get_problem_slug_not_found_raises() -> None:
    """Verify ProblemNotFoundError when ID is not present in /api/problems/all/."""
    mock_all_response = {
        "stat_status_pairs": [
            {"stat": {"frontend_question_id": 1, "question__title_slug": "two-sum"}}
        ]
    }

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=mock_all_response)

    client = LeetCodeClient(transport=httpx.MockTransport(handler))

    with pytest.raises(ProblemNotFoundError) as exc_info:
        client.get_problem_slug(99999)

    assert "does not exist" in str(exc_info.value)


def test_get_problem_success_with_mock() -> None:
    """Verify get_problem retrieves and parses problem with mocked endpoints."""
    two_sum_data = _load_fixture("two_sum.json")

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/graphql":
            return httpx.Response(200, json=two_sum_data)
        return httpx.Response(404)

    client = LeetCodeClient(transport=httpx.MockTransport(handler))
    client._id_to_slug_cache[1] = "two-sum"

    problem = client.get_problem(1)

    assert problem.problem_id == 1
    assert problem.title == "Two Sum"
    assert problem.slug == "two-sum"
    assert problem.difficulty == "Easy"
    assert len(problem.examples) == 3
    assert len(problem.constraints) == 4


def test_get_problem_rate_limit_429_raises() -> None:
    """Verify HTTP 429 triggers LeetCodeRateLimitError with Retry-After handling."""
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, headers={"Retry-After": "30"})

    client = LeetCodeClient(transport=httpx.MockTransport(handler), max_retries=1)
    client._id_to_slug_cache[1] = "two-sum"

    with pytest.raises(LeetCodeRateLimitError) as exc_info:
        client.get_problem(1)

    assert exc_info.value.status_code == 429
    assert exc_info.value.retry_after == 30


def test_get_problem_access_restricted_403_raises() -> None:
    """Verify HTTP 403 triggers ProblemAccessRestrictedError."""
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(403)

    client = LeetCodeClient(transport=httpx.MockTransport(handler), max_retries=1)
    client._id_to_slug_cache[1] = "two-sum"

    with pytest.raises(ProblemAccessRestrictedError) as exc_info:
        client.get_problem(1)

    assert exc_info.value.status_code == 403


def test_get_problem_server_500_retries_and_raises() -> None:
    """Verify HTTP 500 server errors trigger retries and ultimately raise LeetCodeAPIError."""
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(500)

    client = LeetCodeClient(transport=httpx.MockTransport(handler), max_retries=2)
    client._id_to_slug_cache[1] = "two-sum"

    with pytest.raises(LeetCodeAPIError) as exc_info:
        client.get_problem(1)

    assert exc_info.value.status_code == 500
    assert calls == 3  # Initial attempt + 2 retries


def test_get_problem_timeout_retries_and_raises() -> None:
    """Verify network timeouts trigger retries and raise LeetCodeTimeoutError."""
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        raise httpx.ReadTimeout("Timed out reading data")

    client = LeetCodeClient(transport=httpx.MockTransport(handler), max_retries=1)
    client._id_to_slug_cache[1] = "two-sum"

    with pytest.raises(LeetCodeTimeoutError):
        client.get_problem(1)

    assert calls == 2  # Initial attempt + 1 retry


def test_get_problem_paid_only_handling() -> None:
    """Verify that premium-only problems preserve metadata with restricted content."""
    paid_only_data = {
        "data": {
            "question": {
                "questionFrontendId": "250",
                "title": "Count Univalue Subtrees",
                "titleSlug": "count-univalue-subtrees",
                "content": None,
                "isPaidOnly": True,
                "difficulty": "Medium",
                "exampleTestcases": None,
                "topicTags": [{"name": "Tree", "slug": "tree"}],
                "codeSnippets": None,
            }
        }
    }

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=paid_only_data)

    client = LeetCodeClient(transport=httpx.MockTransport(handler))
    client._id_to_slug_cache[250] = "count-univalue-subtrees"

    problem = client.get_problem(250)

    assert problem.problem_id == 250
    assert problem.title == "Count Univalue Subtrees"
    assert problem.is_paid_only is True
    assert problem.description_html == ""
    assert problem.description_text == ""
    assert problem.cpp_starter_code is None
    assert problem.topic_tags == ["Tree"]


def test_get_problem_graphql_errors_raises() -> None:
    """Verify GraphQL errors without data raise LeetCodeAPIError."""
    error_payload = {
        "errors": [{"message": "Field 'nonexistent' not found on Question"}]
    }

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=error_payload)

    client = LeetCodeClient(transport=httpx.MockTransport(handler))
    client._id_to_slug_cache[1] = "two-sum"

    with pytest.raises(LeetCodeAPIError):
        client.get_problem(1)


def test_module_level_helpers_delegate() -> None:
    """Verify module-level get_problem and get_problem_slug delegate to default client."""
    with patch("app.leetcode.client._default_client.get_problem_slug") as mock_slug:
        mock_slug.return_value = "mocked-slug"
        assert get_problem_slug(10) == "mocked-slug"
        mock_slug.assert_called_once_with(10)

    with patch("app.leetcode.client._default_client.get_problem") as mock_prob:
        mock_prob.return_value = "mocked-problem"
        assert get_problem(10) == "mocked-problem"
        mock_prob.assert_called_once_with(10)
