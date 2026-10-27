"""LeetCode API client for problem slug resolution and GraphQL ingestion."""

import logging
import time
from typing import Any

import httpx

from app.leetcode.exceptions import (
    InvalidProblemIDError,
    LeetCodeAPIError,
    LeetCodeError,
    LeetCodeRateLimitError,
    LeetCodeTimeoutError,
    ProblemAccessRestrictedError,
    ProblemNotFoundError,
    ProblemParseError,
)
from app.leetcode.parser import parse_problem_data
from app.leetcode.schemas import LeetCodeProblem

logger = logging.getLogger(__name__)

GRAPHQL_QUESTION_QUERY = """query questionData($titleSlug: String!) {
  question(titleSlug: $titleSlug) {
    questionId
    questionFrontendId
    title
    titleSlug
    content
    isPaidOnly
    difficulty
    exampleTestcases
    topicTags {
      name
      slug
    }
    codeSnippets {
      lang
      langSlug
      code
    }
  }
}"""


class LeetCodeClient:
    """Client for retrieving and parsing LeetCode problems."""

    def __init__(
        self,
        base_url: str = "https://leetcode.com",
        timeout: float = 12.0,
        max_retries: int = 2,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries
        self.transport = transport
        self._id_to_slug_cache: dict[int, str] = {}
        self._slug_to_id_cache: dict[str, int] = {}
        self._cache_initialized = False

    def _get_http_client(self) -> httpx.Client:
        """Create a configured HTTPX client session."""
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko)",
            "Referer": f"{self.base_url}/",
            "Accept": "application/json",
        }
        return httpx.Client(
            base_url=self.base_url,
            headers=headers,
            timeout=self.timeout,
            transport=self.transport,
        )

    def _request_with_retry(
        self,
        method: str,
        endpoint: str,
        **kwargs: Any,
    ) -> httpx.Response:
        """Execute an HTTP request with bounded retry logic for transient failures."""
        attempts = 0
        last_exception: Exception | None = None

        while attempts <= self.max_retries:
            attempts += 1
            try:
                with self._get_http_client() as client:
                    response = client.request(method, endpoint, **kwargs)

                if response.status_code == 429:
                    retry_after_header = response.headers.get("Retry-After")
                    retry_seconds = int(retry_after_header) if retry_after_header and retry_after_header.isdigit() else None
                    raise LeetCodeRateLimitError(
                        message="LeetCode API rate limit exceeded (HTTP 429).",
                        retry_after=retry_seconds,
                    )

                if response.status_code in (401, 403):
                    raise ProblemAccessRestrictedError(
                        f"Access to LeetCode resource was restricted (HTTP {response.status_code}).",
                        status_code=response.status_code,
                    )

                if response.status_code >= 500:
                    if attempts <= self.max_retries:
                        time.sleep(0.5 * attempts)
                        continue
                    raise LeetCodeAPIError(
                        f"LeetCode server error (HTTP {response.status_code}).",
                        status_code=response.status_code,
                    )

                response.raise_for_status()
                return response

            except (httpx.TimeoutException, httpx.ConnectTimeout) as exc:
                last_exception = exc
                if attempts <= self.max_retries:
                    time.sleep(0.5 * attempts)
                    continue
                raise LeetCodeTimeoutError(f"Request to LeetCode timed out: {exc}") from exc

            except (httpx.NetworkError, httpx.ConnectError) as exc:
                last_exception = exc
                if attempts <= self.max_retries:
                    time.sleep(0.5 * attempts)
                    continue
                raise LeetCodeAPIError(f"Network error connecting to LeetCode: {exc}") from exc

            except LeetCodeError:
                raise

            except Exception as exc:
                raise LeetCodeAPIError(f"Unexpected error communicating with LeetCode: {exc}") from exc

        raise LeetCodeAPIError(f"Failed request after {self.max_retries} retries: {last_exception}")

    def refresh_problem_index(self) -> None:
        """Download and cache the full LeetCode problem index (ID to slug mapping)."""
        response = self._request_with_retry("GET", "/api/problems/all/")
        try:
            payload = response.json()
        except Exception as exc:
            raise ProblemParseError(f"Malformed JSON response from /api/problems/all/: {exc}") from exc

        stat_pairs = payload.get("stat_status_pairs", [])
        if not isinstance(stat_pairs, list):
            raise ProblemParseError("Unexpected structure in /api/problems/all/ response.")

        new_id_cache: dict[int, str] = {}
        new_slug_cache: dict[str, int] = {}

        for item in stat_pairs:
            stat = item.get("stat", {})
            frontend_id = stat.get("frontend_question_id")
            title_slug = stat.get("question__title_slug")

            if frontend_id is not None and title_slug:
                try:
                    num_id = int(frontend_id)
                    new_id_cache[num_id] = str(title_slug)
                    new_slug_cache[str(title_slug)] = num_id
                except (ValueError, TypeError):
                    continue

        self._id_to_slug_cache.update(new_id_cache)
        self._slug_to_id_cache.update(new_slug_cache)
        self._cache_initialized = True
        logger.info("Cached %d LeetCode problem mappings.", len(self._id_to_slug_cache))

    def get_problem_slug(self, problem_id: int) -> str:
        """Resolve a numeric frontend problem ID to its canonical URL slug.

        Args:
            problem_id: Positive integer problem ID (e.g., 1 for Two Sum).

        Returns:
            str: URL title slug (e.g., 'two-sum').

        Raises:
            InvalidProblemIDError: If problem_id is not a positive integer.
            ProblemNotFoundError: If problem_id does not exist on LeetCode.
        """
        if not isinstance(problem_id, int) or problem_id <= 0:
            raise InvalidProblemIDError(f"Problem ID must be a positive integer, got: {problem_id}")

        # Check in-memory cache
        if problem_id in self._id_to_slug_cache:
            return self._id_to_slug_cache[problem_id]

        # Fetch index once on cache miss
        if not self._cache_initialized:
            self.refresh_problem_index()
            if problem_id in self._id_to_slug_cache:
                return self._id_to_slug_cache[problem_id]

        raise ProblemNotFoundError(f"LeetCode problem with ID {problem_id} does not exist.")

    def get_problem_by_slug(self, slug: str, problem_id: int | None = None) -> LeetCodeProblem:
        """Fetch and parse detailed problem information using its URL slug.

        Args:
            slug: Problem title slug (e.g., 'two-sum').
            problem_id: Optional numeric ID for validation or fallback.

        Returns:
            LeetCodeProblem: Normalized and validated problem object.
        """
        if not slug or not slug.strip():
            raise ProblemNotFoundError("Cannot fetch problem with empty slug.")

        headers = {"Referer": f"{self.base_url}/problems/{slug}/"}
        payload = {
            "query": GRAPHQL_QUESTION_QUERY,
            "variables": {"titleSlug": slug.strip()},
        }

        response = self._request_with_retry("POST", "/graphql", json=payload, headers=headers)

        try:
            data = response.json()
        except Exception as exc:
            raise ProblemParseError(f"Malformed GraphQL JSON response: {exc}") from exc

        if not isinstance(data, dict):
            raise ProblemParseError("GraphQL response was not a dictionary.")

        if "errors" in data and not data.get("data"):
            raise LeetCodeAPIError(f"GraphQL returned error: {data['errors']}")

        question_data = data.get("data", {}).get("question")
        if question_data is None:
            raise ProblemNotFoundError(f"LeetCode problem '{slug}' not found.")

        resolved_id = problem_id or self._slug_to_id_cache.get(slug)
        return parse_problem_data(question_data, fallback_problem_id=resolved_id)

    def get_problem(self, problem_id: int) -> LeetCodeProblem:
        """Fetch problem information by its numeric frontend ID.

        Args:
            problem_id: Positive integer problem ID.

        Returns:
            LeetCodeProblem: Complete normalized problem domain model.
        """
        slug = self.get_problem_slug(problem_id)
        return self.get_problem_by_slug(slug, problem_id=problem_id)


# Module-level client instance and functional interface
_default_client = LeetCodeClient()


def get_problem_slug(problem_id: int) -> str:
    """Resolve a numeric LeetCode problem ID to its title slug using the default client."""
    return _default_client.get_problem_slug(problem_id)


def get_problem(problem_id: int) -> LeetCodeProblem:
    """Fetch complete LeetCode problem data by numeric ID using the default client."""
    return _default_client.get_problem(problem_id)
