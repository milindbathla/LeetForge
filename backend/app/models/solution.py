"""Pydantic models for C++17 algorithmic solution candidates."""

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class AlgorithmSolution(BaseModel):
    """Structured candidate solution for an algorithmic approach."""

    model_config = ConfigDict(extra="ignore")

    approach_name: str = Field(
        ...,
        description="Name of the algorithmic strategy (e.g., 'Brute Force Nested Loops', 'Hash Map Lookup').",
    )
    explanation: str = Field(
        ...,
        description="Clear breakdown of how the algorithm works and why it satisfies constraints.",
    )
    code: str = Field(
        ...,
        description="Complete C++17 solution implementation matching the official LeetCode signature.",
    )
    time_complexity: str = Field(
        ...,
        description="Claimed time complexity in Big-O notation (e.g., 'O(n^2)', 'O(n)').",
    )
    space_complexity: str = Field(
        ...,
        description="Claimed auxiliary space complexity in Big-O notation (e.g., 'O(1)', 'O(n)').",
    )
    key_data_structures: list[str] = Field(
        default_factory=list,
        description="Primary data structures employed (e.g., ['unordered_map', 'vector']).",
    )
    edge_cases_handled: list[str] = Field(
        default_factory=list,
        description="Specific boundary and edge conditions accounted for by the code.",
    )
    generation_status: Literal["generated_unverified", "generation_failed"] = Field(
        default="generated_unverified",
        description="Evidence status. Must remain unverified until compiled and executed in Phase 4.",
    )

    @field_validator("approach_name", "explanation", "time_complexity", "space_complexity")
    @classmethod
    def validate_non_empty_strings(cls, v: str) -> str:
        """Ensure required text fields are not blank."""
        if not v or not v.strip():
            raise ValueError("Field cannot be empty or whitespace.")
        return v.strip()

    @field_validator("code")
    @classmethod
    def validate_and_clean_cpp_code(cls, v: str) -> str:
        """Validate C++ code structure, strip markdown fences, and disallow main()."""
        if not v or not v.strip():
            raise ValueError("C++ solution code cannot be empty.")

        cleaned = v.strip()

        # Strip accidental markdown code fences if emitted by the LLM
        cleaned = re.sub(r"^```(?:cpp|c\+\+|cc)?\s*\n", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\n```\s*$", "", cleaned)
        cleaned = cleaned.strip()

        if not cleaned:
            raise ValueError("C++ solution code cannot be empty after stripping code fences.")

        # Disallow markdown backticks inside raw code
        if "```" in cleaned:
            raise ValueError("C++ code must not contain markdown code fences.")

        # Ensure official class Solution structure is present
        if "class Solution" not in cleaned:
            raise ValueError("C++ solution code must define 'class Solution'.")

        # Disallow standalone main() function
        if re.search(r"\bint\s+main\s*\(", cleaned):
            raise ValueError("C++ solution must not contain a standalone 'main()' function.")

        return cleaned


class SolutionGenerationResult(BaseModel):
    """Result container containing both baseline and optimized solution candidates."""

    model_config = ConfigDict(extra="ignore")

    problem_id: int = Field(..., description="Frontend numeric LeetCode problem ID.")
    title: str = Field(..., description="Problem title.")
    slug: str = Field(..., description="Problem URL slug.")
    brute_force: AlgorithmSolution = Field(
        ...,
        description="Straightforward baseline candidate (unverified reference).",
    )
    optimized: AlgorithmSolution = Field(
        ...,
        description="Optimized algorithmic candidate.",
    )
    starter_code_used: str | None = Field(
        default=None,
        description="The authoritative C++ starter template used to constrain generation.",
    )
    generation_status: Literal["generated_unverified", "generation_failed"] = Field(
        default="generated_unverified",
        description="High-level verification level for the generation pair.",
    )
    notes: list[str] = Field(
        default_factory=list,
        description="Observations regarding feasibility, complexity trade-offs, or signature preservation.",
    )
