"""Tests for LeetCode Pydantic domain models and schemas."""

import pytest
from pydantic import ValidationError

from app.leetcode.schemas import (
    CodeSnippet,
    LeetCodeProblem,
    ProblemExample,
    ProblemMetadata,
)


def test_problem_example_instantiation_and_defaults() -> None:
    """Verify ProblemExample handles optional fields and empty initialization."""
    example = ProblemExample()
    assert example.input is None
    assert example.output is None
    assert example.explanation is None

    example2 = ProblemExample(input="nums = [1, 2]", output="3", explanation="1 + 2 = 3")
    assert example2.input == "nums = [1, 2]"
    assert example2.output == "3"
    assert example2.explanation == "1 + 2 = 3"


def test_code_snippet_validation() -> None:
    """Verify CodeSnippet model requires language, slug, and code."""
    snippet = CodeSnippet(
        language="C++",
        language_slug="cpp",
        code="class Solution {};",
    )
    assert snippet.language == "C++"
    assert snippet.language_slug == "cpp"
    assert snippet.code == "class Solution {};"

    with pytest.raises(ValidationError):
        CodeSnippet(language="C++", language_slug="cpp")  # missing code


def test_problem_metadata_validation() -> None:
    """Verify ProblemMetadata structure and validation."""
    meta = ProblemMetadata(
        problem_id=1,
        title="Two Sum",
        slug="two-sum",
        difficulty="Easy",
        is_paid_only=False,
    )
    assert meta.problem_id == 1
    assert meta.title == "Two Sum"
    assert meta.difficulty == "Easy"
    assert meta.is_paid_only is False


def test_leetcode_problem_full_instantiation() -> None:
    """Verify LeetCodeProblem accepts valid fields and provides defaults."""
    problem = LeetCodeProblem(
        problem_id=1,
        title="Two Sum",
        slug="two-sum",
        difficulty="Easy",
        description_html="<p>Two Sum problem</p>",
        description_text="Two Sum problem",
        constraints=["2 <= nums.length <= 10^4"],
        examples=[ProblemExample(input="nums=[2,7]", output="[0,1]")],
        cpp_starter_code="class Solution {};",
        topic_tags=["Array", "Hash Table"],
        source_url="https://leetcode.com/problems/two-sum/",
    )

    assert problem.problem_id == 1
    assert problem.title == "Two Sum"
    assert len(problem.constraints) == 1
    assert len(problem.examples) == 1
    assert problem.examples[0].input == "nums=[2,7]"
    assert problem.is_paid_only is False
    assert problem.source_url == "https://leetcode.com/problems/two-sum/"


def test_leetcode_problem_missing_required_fields_raises() -> None:
    """Verify that omitting required fields raises ValidationError."""
    with pytest.raises(ValidationError):
        LeetCodeProblem(problem_id=1, title="Missing slug and difficulty")
