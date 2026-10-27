"""Custom exceptions for the LeetForge API layer."""


class ConcurrencyLimitExceededError(Exception):
    """Raised when active concurrent solve jobs reach configured maximum."""

    pass


class ExecutionDisabledError(Exception):
    """Raised when code execution is disabled by server configuration."""

    pass
