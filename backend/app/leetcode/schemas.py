"""Pydantic schemas for LeetCode problems and metadata."""

from pydantic import BaseModel, ConfigDict, Field


class ProblemExample(BaseModel):
    """Structured example with input, output, and optional explanation."""

    model_config = ConfigDict(extra="ignore")

    input: str | None = Field(default=None, description="Input representation for the example.")
    output: str | None = Field(default=None, description="Expected output for the example.")
    explanation: str | None = Field(default=None, description="Optional step-by-step explanation.")


class CodeSnippet(BaseModel):
    """Starter code snippet for a specific programming language."""

    model_config = ConfigDict(extra="ignore")

    language: str = Field(..., description="Display language name (e.g., C++, Python3).")
    language_slug: str = Field(..., description="Canonical language slug (e.g., cpp, python3).")
    code: str = Field(..., description="Starter code template for the problem.")


class ProblemMetadata(BaseModel):
    """Core summary metadata for a LeetCode problem."""

    model_config = ConfigDict(extra="ignore")

    problem_id: int = Field(..., description="Frontend problem number.")
    title: str = Field(..., description="Problem title.")
    slug: str = Field(..., description="Canonical URL title slug.")
    difficulty: str = Field(..., description="Difficulty level (Easy, Medium, Hard).")
    is_paid_only: bool = Field(default=False, description="Whether the problem requires LeetCode Premium.")


class LeetCodeProblem(BaseModel):
    """Complete structured and normalized LeetCode problem contract."""

    model_config = ConfigDict(extra="ignore")

    problem_id: int = Field(..., description="Frontend problem number (e.g., 1).")
    title: str = Field(..., description="Problem title (e.g., Two Sum).")
    slug: str = Field(..., description="URL slug (e.g., two-sum).")
    difficulty: str = Field(..., description="Difficulty level (Easy, Medium, Hard).")

    description_html: str = Field(default="", description="Original raw HTML description.")
    description_text: str = Field(default="", description="Normalized plain-text description.")

    constraints: list[str] = Field(default_factory=list, description="Extracted mathematical and input constraints.")
    examples: list[ProblemExample] = Field(default_factory=list, description="Extracted structured input/output examples.")

    example_testcases: str | None = Field(default=None, description="Raw example testcase string from GraphQL.")
    cpp_starter_code: str | None = Field(default=None, description="Extracted C++ starter code snippet.")

    topic_tags: list[str] = Field(default_factory=list, description="List of algorithm and data structure tags.")
    is_paid_only: bool = Field(default=False, description="Whether full problem content is restricted to Premium.")
    source_url: str = Field(default="", description="Original canonical LeetCode problem URL.")
