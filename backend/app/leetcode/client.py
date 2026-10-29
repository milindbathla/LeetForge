"""LeetCode API client for problem slug resolution and GraphQL ingestion."""

import logging
import time
from typing import Any

import httpx

from app.leetcode.exceptions import (
    InvalidProblemIDError,
    LeetCodeAPIError,
    LeetCodeError,
    LeetCodeNetworkError,
    LeetCodeRateLimitError,
    LeetCodeServiceUnavailableError,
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

GRAPHQL_QUESTION_LIST_QUERY = """query problemsetQuestionList($categorySlug: String, $limit: Int, $skip: Int, $filters: QuestionListFilterInput) {
  problemsetQuestionList: questionList(
    categorySlug: $categorySlug
    limit: $limit
    skip: $skip
    filters: $filters
  ) {
    total: totalNum
    questions: data {
      frontendQuestionId: questionFrontendId
      title
      titleSlug
      paidOnly: isPaidOnly
    }
  }
}"""

# Built-in canonical index of common and benchmark LeetCode problems
# Provides immediate 0-ms resolution and offline fallback for key problem IDs
COMMON_BENCHMARK_SLUGS: dict[int, str] = {
    1: "two-sum",
    2: "add-two-numbers",
    3: "longest-substring-without-repeating-characters",
    4: "median-of-two-sorted-arrays",
    5: "longest-palindromic-substring",
    9: "palindrome-number",
    11: "container-with-most-water",
    15: "3sum",
    19: "remove-nth-node-from-end-of-list",
    20: "valid-parentheses",
    21: "merge-two-sorted-lists",
    22: "generate-parentheses",
    23: "merge-k-sorted-lists",
    26: "remove-duplicates-from-sorted-array",
    33: "search-in-rotated-sorted-array",
    35: "search-insert-position",
    39: "combination-sum",
    42: "trapping-rain-water",
    46: "permutations",
    48: "rotate-image",
    49: "group-anagrams",
    53: "maximum-subarray",
    54: "spiral-matrix",
    55: "jump-game",
    56: "merge-intervals",
    70: "climbing-stairs",
    72: "edit-distance",
    74: "search-a-2d-matrix",
    75: "sort-colors",
    76: "minimum-window-substring",
    78: "subsets",
    79: "word-search",
    84: "largest-rectangle-in-histogram",
    94: "binary-tree-inorder-traversal",
    98: "validate-binary-search-tree",
    100: "same-tree",
    101: "symmetric-tree",
    102: "binary-tree-level-order-traversal",
    104: "maximum-depth-of-binary-tree",
    105: "construct-binary-tree-from-preorder-and-inorder-traversal",
    121: "best-time-to-buy-and-sell-stock",
    124: "binary-tree-maximum-path-sum",
    125: "valid-palindrome",
    128: "longest-consecutive-sequence",
    133: "clone-graph",
    136: "single-number",
    138: "copy-list-with-random-pointer",
    139: "word-break",
    141: "linked-list-cycle",
    143: "reorder-list",
    146: "lru-cache",
    152: "maximum-product-subarray",
    153: "find-minimum-in-rotated-sorted-array",
    155: "min-stack",
    169: "majority-element",
    198: "house-robber",
    200: "number-of-islands",
    206: "reverse-linked-list",
    207: "course-schedule",
    208: "implement-trie-prefix-tree",
    215: "kth-largest-element-in-an-array",
    217: "contains-duplicate",
    226: "invert-binary-tree",
    230: "kth-smallest-element-in-a-bst",
    235: "lowest-common-ancestor-of-a-binary-search-tree",
    236: "lowest-common-ancestor-of-a-binary-tree",
    238: "product-of-array-except-self",
    239: "sliding-window-maximum",
    242: "valid-anagram",
    295: "find-median-from-data-stream",
    300: "longest-increasing-subsequence",
    322: "coin-change",
    347: "top-k-frequent-elements",
    380: "insert-delete-getrandom-o1",
    416: "partition-equal-subset-sum",
    424: "longest-repeating-character-replacement",
    435: "non-overlapping-intervals",
    543: "diameter-of-binary-tree",
    572: "subtree-of-another-tree",
    647: "palindromic-substrings",
    704: "binary-search",
    1143: "longest-common-subsequence",
}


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
        """Create a configured HTTPX client session with modern browser headers."""
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            ),
            "Referer": f"{self.base_url}/",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "en-US,en;q=0.9",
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
        """Execute an HTTP request with bounded retry logic and strict error classification."""
        attempts = 0
        last_exception: Exception | None = None

        while attempts <= self.max_retries:
            attempts += 1
            try:
                with self._get_http_client() as client:
                    response = client.request(method, endpoint, **kwargs)

                # Rate limiting (HTTP 429)
                if response.status_code == 429:
                    retry_after_header = response.headers.get("Retry-After")
                    retry_seconds = (
                        int(retry_after_header)
                        if retry_after_header and retry_after_header.isdigit()
                        else None
                    )
                    raise LeetCodeRateLimitError(
                        message="LeetCode API rate limit exceeded (HTTP 429).",
                        retry_after=retry_seconds,
                    )

                # Forbidden / Unauthorized (HTTP 401, 403)
                if response.status_code in (401, 403):
                    content_type = response.headers.get("content-type", "").lower()
                    body_snippet = response.text[:400] if hasattr(response, "text") else ""

                    # Distinguish Cloudflare anti-bot challenge from actual problem restriction
                    is_cloudflare = (
                        "text/html" in content_type
                        or "cf-mitigated" in response.headers
                        or "Just a moment..." in body_snippet
                        or "challenges.cloudflare.com" in body_snippet
                    )
                    if is_cloudflare:
                        raise LeetCodeServiceUnavailableError(
                            "LeetCode anti-bot challenge or Cloudflare access restriction encountered (HTTP 403).",
                            status_code=403,
                        )

                    raise ProblemAccessRestrictedError(
                        f"Access to LeetCode resource was restricted (HTTP {response.status_code}).",
                        status_code=response.status_code,
                    )

                # Upstream server errors (HTTP 5xx)
                if response.status_code >= 500:
                    if attempts <= self.max_retries:
                        time.sleep(0.5 * attempts)
                        continue
                    raise LeetCodeServiceUnavailableError(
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
                raise LeetCodeNetworkError(f"Network error connecting to LeetCode: {exc}") from exc

            except LeetCodeError:
                raise

            except Exception as exc:
                raise LeetCodeAPIError(f"Unexpected error communicating with LeetCode: {exc}") from exc

        raise LeetCodeAPIError(f"Failed request after {self.max_retries} retries: {last_exception}")

    def _resolve_slug_via_graphql(self, problem_id: int) -> str:
        """Resolve a problem ID to slug via targeted GraphQL questionList query."""
        payload = {
            "query": GRAPHQL_QUESTION_LIST_QUERY,
            "variables": {
                "categorySlug": "",
                "skip": 0,
                "limit": 50,
                "filters": {"searchKeywords": str(problem_id)},
            },
        }
        response = self._request_with_retry("POST", "/graphql", json=payload)
        try:
            data = response.json()
        except Exception as exc:
            raise ProblemParseError(f"Malformed GraphQL JSON response: {exc}") from exc

        if not isinstance(data, dict):
            raise ProblemParseError("GraphQL response was not a dictionary.")

        if "errors" in data and not data.get("data"):
            raise LeetCodeAPIError(f"GraphQL returned error: {data['errors']}")

        questions = (
            data.get("data", {})
            .get("problemsetQuestionList", {})
            .get("questions", [])
        )
        if isinstance(questions, list):
            for item in questions:
                raw_id = item.get("frontendQuestionId")
                slug = item.get("titleSlug")
                if raw_id and slug:
                    try:
                        num_id = int(raw_id)
                        self._id_to_slug_cache[num_id] = str(slug)
                        self._slug_to_id_cache[str(slug)] = num_id
                    except (ValueError, TypeError):
                        continue

        if problem_id in self._id_to_slug_cache:
            return self._id_to_slug_cache[problem_id]

        raise ProblemNotFoundError(f"LeetCode problem with ID {problem_id} does not exist.")

    def _refresh_index_via_graphql(self, limit: int = 100) -> None:
        """Query top problems via GraphQL to populate index."""
        payload = {
            "query": GRAPHQL_QUESTION_LIST_QUERY,
            "variables": {"categorySlug": "", "skip": 0, "limit": limit, "filters": {}},
        }
        try:
            response = self._request_with_retry("POST", "/graphql", json=payload)
            data = response.json()
            questions = (
                data.get("data", {})
                .get("problemsetQuestionList", {})
                .get("questions", [])
            )
            if isinstance(questions, list):
                for item in questions:
                    raw_id = item.get("frontendQuestionId")
                    slug = item.get("titleSlug")
                    if raw_id and slug:
                        try:
                            num_id = int(raw_id)
                            self._id_to_slug_cache[num_id] = str(slug)
                            self._slug_to_id_cache[str(slug)] = num_id
                        except (ValueError, TypeError):
                            continue
            self._cache_initialized = True
        except Exception as exc:
            logger.debug("GraphQL index refresh failed: %s", exc)

    def refresh_problem_index(self) -> None:
        """Download and cache problem mappings using REST or fallback to GraphQL."""
        # First attempt REST index (supported by legacy unit test mocks)
        try:
            response = self._request_with_retry("GET", "/api/problems/all/")
            content_type = response.headers.get("content-type", "").lower()
            if "json" in content_type:
                payload = response.json()
                stat_pairs = payload.get("stat_status_pairs", [])
                if isinstance(stat_pairs, list) and stat_pairs:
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
                    return
        except Exception as exc:
            logger.debug("REST /api/problems/all/ index unavailable (%s); falling back to GraphQL.", exc)

        # Fall back to GraphQL index
        self._refresh_index_via_graphql()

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

        # 1. In-memory cache
        if problem_id in self._id_to_slug_cache:
            return self._id_to_slug_cache[problem_id]

        # 2. Fast resolution via built-in canonical benchmark problem index
        if problem_id in COMMON_BENCHMARK_SLUGS:
            slug = COMMON_BENCHMARK_SLUGS[problem_id]
            self._id_to_slug_cache[problem_id] = slug
            self._slug_to_id_cache[slug] = problem_id
            return slug

        # 3. Targeted GraphQL resolution (modern API)
        try:
            return self._resolve_slug_via_graphql(problem_id)
        except ProblemNotFoundError:
            raise
        except Exception as exc:
            logger.debug("GraphQL slug resolution failed (%s); checking index fallback.", exc)

        # 4. Fallback index refresh (covers mock transport in unit test suites)
        if not self._cache_initialized:
            self.refresh_problem_index()
            if problem_id in self._id_to_slug_cache:
                return self._id_to_slug_cache[problem_id]

        raise ProblemNotFoundError(f"LeetCode problem with ID {problem_id} does not exist.")

    def get_problem_by_slug(
        self,
        slug: str,
        problem_id: int | None = None,
        require_unrestricted: bool = False,
    ) -> LeetCodeProblem:
        """Fetch and parse detailed problem information using its URL slug.

        Args:
            slug: Problem title slug (e.g., 'two-sum').
            problem_id: Optional numeric ID for validation or fallback.
            require_unrestricted: If True, raises ProblemAccessRestrictedError for premium problems.

        Returns:
            LeetCodeProblem: Normalized and validated problem object.
        """
        if not slug or not slug.strip():
            raise ProblemNotFoundError("Cannot fetch problem with empty slug.")

        headers = {
            "Referer": f"{self.base_url}/problems/{slug}/",
            "Content-Type": "application/json",
        }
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

        # Check GraphQL error responses
        if "errors" in data:
            errors = data.get("errors")
            if not data.get("data") or data.get("data", {}).get("question") is None:
                err_msg = str(errors)
                if any(k in err_msg.lower() for k in ("premium", "restricted", "permission", "unauthorized")):
                    raise ProblemAccessRestrictedError(
                        f"Access to problem '{slug}' is restricted: {err_msg}",
                        status_code=403,
                    )
                raise LeetCodeAPIError(f"GraphQL returned error: {err_msg}")

        question_data = data.get("data", {}).get("question")
        if question_data is None:
            raise ProblemNotFoundError(f"LeetCode problem '{slug}' not found.")

        # Check for genuine premium-only problem
        is_paid_only = bool(question_data.get("isPaidOnly", False))
        if require_unrestricted and is_paid_only:
            resolved_id = problem_id or self._slug_to_id_cache.get(slug) or 0
            title = question_data.get("title") or slug
            raise ProblemAccessRestrictedError(
                f"Problem #{resolved_id} ('{title}') is a LeetCode Premium problem and cannot be fetched.",
                status_code=403,
            )

        resolved_id = problem_id or self._slug_to_id_cache.get(slug)
        return parse_problem_data(question_data, fallback_problem_id=resolved_id)

    def get_problem(
        self,
        problem_id: int,
        require_unrestricted: bool = False,
    ) -> LeetCodeProblem:
        """Fetch problem information by its numeric frontend ID.

        Args:
            problem_id: Positive integer problem ID.
            require_unrestricted: If True, raises ProblemAccessRestrictedError for premium problems.

        Returns:
            LeetCodeProblem: Complete normalized problem domain model.
        """
        slug = self.get_problem_slug(problem_id)
        return self.get_problem_by_slug(
            slug,
            problem_id=problem_id,
            require_unrestricted=require_unrestricted,
        )


# Module-level client instance and functional interface
_default_client = LeetCodeClient()


def get_problem_slug(problem_id: int) -> str:
    """Resolve a numeric LeetCode problem ID to its title slug using the default client."""
    return _default_client.get_problem_slug(problem_id)


def get_problem(problem_id: int, require_unrestricted: bool = False) -> LeetCodeProblem:
    """Fetch complete LeetCode problem data by numeric ID using the default client."""
    return _default_client.get_problem(problem_id, require_unrestricted=require_unrestricted)
