"""LeetCode ingestion and problem retrieval module."""

from app.leetcode.client import LeetCodeClient, get_problem, get_problem_slug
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
from app.leetcode.parser import (
    extract_constraints,
    extract_cpp_starter_code,
    extract_examples,
    extract_topic_tags,
    html_to_plain_text,
    parse_problem_data,
)
from app.leetcode.schemas import (
    CodeSnippet,
    LeetCodeProblem,
    ProblemExample,
    ProblemMetadata,
)

__all__ = [
    "LeetCodeClient",
    "get_problem",
    "get_problem_slug",
    "LeetCodeProblem",
    "ProblemMetadata",
    "ProblemExample",
    "CodeSnippet",
    "LeetCodeError",
    "InvalidProblemIDError",
    "ProblemNotFoundError",
    "LeetCodeAPIError",
    "LeetCodeRateLimitError",
    "LeetCodeTimeoutError",
    "ProblemAccessRestrictedError",
    "ProblemParseError",
    "html_to_plain_text",
    "extract_constraints",
    "extract_examples",
    "extract_cpp_starter_code",
    "extract_topic_tags",
    "parse_problem_data",
]
