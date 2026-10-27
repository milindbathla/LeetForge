"""Classification, sanitization, and handling for LLM and Gemini API errors."""

import logging
from typing import Any

logger = logging.getLogger(__name__)


class ErrorCategory:
    """Standardized error classifications for LLM operations."""

    GEMINI_QUOTA_EXCEEDED = "GEMINI_QUOTA_EXCEEDED"
    GEMINI_RATE_LIMITED = "GEMINI_RATE_LIMITED"
    GEMINI_UNAVAILABLE = "GEMINI_UNAVAILABLE"
    GEMINI_AUTH_ERROR = "GEMINI_AUTH_ERROR"
    LLM_PARSING_FAILED = "LLM_PARSING_FAILED"
    LLM_GENERATION_FAILED = "LLM_GENERATION_FAILED"


class SolutionGenerationError(ValueError):
    """Exception raised when solution generation fails with sanitized diagnostics."""

    def __init__(self, category: str, user_message: str, original_error: Exception | None = None) -> None:
        super().__init__(user_message)
        self.category = category
        self.user_message = user_message
        self.original_error = original_error


def classify_llm_exception(exc: Exception, operation: str = "Solution generation") -> tuple[str, str, bool]:
    """Classify an LLM exception into a standardized category, sanitized message, and retryable flag.

    Args:
        exc: Raw exception raised during LLM invocation.
        operation: Human-readable label for the failing operation.

    Returns:
        tuple[str, str, bool]: (error_category, user_friendly_message, is_retryable)
    """
    exc_str = str(exc)
    exc_type = type(exc).__name__

    # Log technical diagnostics in backend logs without exposing secrets
    logger.error("LLM failure during %s [%s]: %s", operation, exc_type, exc)

    # 1. Quota Exhaustion / Daily Resource Exhausted (429 RESOURCE_EXHAUSTED)
    if (
        "RESOURCE_EXHAUSTED" in exc_str
        or "ResourceExhausted" in exc_type
        or ("429" in exc_str and ("quota" in exc_str.lower() or "free tier" in exc_str.lower() or "exceeded" in exc_str.lower()))
        or "quota exceeded" in exc_str.lower()
    ):
        return (
            ErrorCategory.GEMINI_QUOTA_EXCEEDED,
            "Gemini API quota exceeded (Gemini quota exceeded). Solution generation is temporarily unavailable. Please check your quota or try again after it resets.",
            False,  # Daily / exhausted quotas must NOT be retried
        )

    # 2. Transient Rate Limit (e.g. per-minute short spike)
    if "429" in exc_str or "rate limit" in exc_str.lower():
        return (
            ErrorCategory.GEMINI_RATE_LIMITED,
            "Gemini API rate limit reached. Please wait a moment before trying again.",
            True,
        )

    # 3. Upstream Unavailable (503 / 500)
    if "503" in exc_str or "UNAVAILABLE" in exc_str or "ServiceUnavailable" in exc_type:
        return (
            ErrorCategory.GEMINI_UNAVAILABLE,
            "Gemini service is temporarily unavailable (503). Please try again shortly.",
            True,
        )

    # 4. Authentication / API Key issues
    if (
        "401" in exc_str
        or "403" in exc_str
        or "API_KEY_INVALID" in exc_str
        or "Unauthenticated" in exc_type
        or "PermissionDenied" in exc_type
    ):
        return (
            ErrorCategory.GEMINI_AUTH_ERROR,
            "Gemini API authentication failed. Verify that a valid GEMINI_API_KEY is configured in backend settings.",
            False,
        )

    # 5. Schema / JSON parsing failure from LLM output
    if "validation" in exc_str.lower() or "json" in exc_str.lower() or "OutputParserException" in exc_type:
        return (
            ErrorCategory.LLM_PARSING_FAILED,
            "The model output could not be parsed into the expected solution schema.",
            True,
        )

    # 6. Default fallback
    return (
        ErrorCategory.LLM_GENERATION_FAILED,
        f"{operation} failed due to an unexpected model error. Please try again.",
        True,
    )
