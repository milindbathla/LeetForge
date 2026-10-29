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

    def __init__(self, message: str = "Request to LeetCode timed out.", status_code: int = 504) -> None:
        super().__init__(message, status_code=status_code)


class LeetCodeNetworkError(LeetCodeAPIError):
    """Raised when a low-level network failure or connection error occurs communicating with LeetCode."""

    def __init__(self, message: str = "Network error connecting to LeetCode.", status_code: int = 502) -> None:
        super().__init__(message, status_code=status_code)


class LeetCodeServiceUnavailableError(LeetCodeAPIError):
    """Raised when LeetCode is temporarily unavailable, down for maintenance, or encountering server errors."""

    def __init__(self, message: str = "LeetCode service is temporarily unavailable.", status_code: int = 503) -> None:
        super().__init__(message, status_code=status_code)


class ProblemAccessRestrictedError(LeetCodeAPIError):
    """Raised when a problem is premium-only or access is forbidden."""

    def __init__(self, message: str = "Problem is premium-only or access is restricted.", status_code: int = 403) -> None:
        super().__init__(message, status_code=status_code)


class ProblemParseError(LeetCodeError):
    """Raised when raw LeetCode problem content cannot be parsed or normalized."""
