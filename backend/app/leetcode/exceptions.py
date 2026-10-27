"""Custom exception hierarchy for LeetCode problem ingestion."""


class LeetCodeError(Exception):
    """Base exception for all LeetCode retrieval and ingestion errors."""


class InvalidProblemIDError(LeetCodeError):
    """Raised when an invalid problem ID is supplied (e.g., non-positive integer)."""


class ProblemNotFoundError(LeetCodeError):
    """Raised when a problem cannot be found for the specified ID or slug."""


class LeetCodeAPIError(LeetCodeError):
    """Raised when the LeetCode API returns an error or an unexpected status code."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class LeetCodeRateLimitError(LeetCodeAPIError):
    """Raised when LeetCode API returns HTTP 429 (Too Many Requests)."""

    def __init__(self, message: str = "LeetCode API rate limit exceeded.", retry_after: int | None = None) -> None:
        super().__init__(message, status_code=429)
        self.retry_after = retry_after


class LeetCodeTimeoutError(LeetCodeAPIError):
    """Raised when a request to LeetCode times out."""


class ProblemAccessRestrictedError(LeetCodeAPIError):
    """Raised when a problem is premium-only or access is forbidden."""


class ProblemParseError(LeetCodeError):
    """Raised when raw LeetCode problem content cannot be parsed or normalized."""
