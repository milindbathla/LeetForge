"""Pydantic models for test cases, provenance, and shared execution harness contracts."""

from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ComparisonStrategy(str, Enum):
    """Strategy for validating candidate output against expected results in Phase 4."""

    EXACT_MATCH = "exact_match"
    ORDER_INSENSITIVE_ARRAY = "order_insensitive_array"
    IN_PLACE_MODIFICATION = "in_place_modification"
    LINKED_LIST_EQUALITY = "linked_list_equality"
    TREE_EQUALITY = "tree_equality"
    FLOAT_TOLERANCE = "float_tolerance"
    CUSTOM_CHECKER = "custom_checker"


class TestCase(BaseModel):
    """Unified test case schema for both official examples and AI-generated cases."""

    __test__ = False
    model_config = ConfigDict(extra="ignore")

    id: str = Field(..., description="Unique test case identifier (e.g., 'tc-1', 'official-1').")
    name: str = Field(..., description="Descriptive title of the test scenario.")
    category: str = Field(
        ...,
        description="Scenario category (official_example, boundary, normal, edge_case, adversarial).",
    )
    input_data: str = Field(..., description="Formatted input arguments conforming to the problem signature.")
    expected_output: str | None = Field(
        default=None,
        description="Expected return value or modified state.",
    )
    expected_output_status: Literal["official", "independently_verified", "unverified", "unknown"] = Field(
        default="unverified",
        description="Evidence classification of the expected output. AI proposals are strictly 'unverified'.",
    )
    source: Literal["official_example", "ai_generated", "deterministic_generated"] = Field(
        default="ai_generated",
        description="Origin of the test case.",
    )
    explanation: str | None = Field(
        default=None,
        description="Rationale explaining what specific algorithmic edge condition is being evaluated.",
    )

    @model_validator(mode="after")
    def enforce_output_provenance(self) -> "TestCase":
        """Enforce that AI-generated cases are never falsely classified as official."""
        if self.source == "ai_generated" and self.expected_output_status == "official":
            raise ValueError(
                "Integrity violation: AI-generated test cases must not be labeled as 'official' expected output."
            )
        return self


class HarnessContract(BaseModel):
    """Specification of the shared execution contract for evaluating both candidates."""

    model_config = ConfigDict(extra="ignore")

    problem_id: int = Field(..., description="LeetCode problem ID.")
    method_name: str = Field(..., description="Target Solution member function name.")
    argument_types: list[str] = Field(
        default_factory=list,
        description="Ordered C++ parameter types (e.g., ['vector<int>&', 'int']).",
    )
    return_type: str = Field(..., description="Expected C++ return type (e.g., 'vector<int>', 'bool', 'void').")
    comparison_strategy: ComparisonStrategy = Field(
        default=ComparisonStrategy.EXACT_MATCH,
        description="Verification comparator applied across both solutions.",
    )
    supports_differential_testing: bool = Field(
        default=True,
        description="Whether outputs from brute-force and optimized can be compared directly.",
    )
    is_supported_for_execution: bool = Field(
        default=True,
        description="Whether this signature is within the supported execution subset for MVP.",
    )
    unsupported_reason: str | None = Field(
        default=None,
        description="Documentation of unsupported structures (e.g., interactive, custom concurrency).",
    )


class TestGenerationResult(BaseModel):
    """Aggregated test suite containing official and synthesized test cases."""

    __test__ = False
    model_config = ConfigDict(extra="ignore")

    problem_id: int = Field(..., description="LeetCode problem ID.")
    test_cases: list[TestCase] = Field(default_factory=list, description="Ordered list of test cases.")
    total_cases: int = Field(default=0, description="Total count of test cases in suite.")
    official_count: int = Field(default=0, description="Number of official example-derived test cases.")
    ai_generated_count: int = Field(default=0, description="Number of AI-synthesized test cases.")
    harness_contract: HarnessContract | None = Field(
        default=None,
        description="Shared execution contract governing future C++ compilation and runs.",
    )
    notes: list[str] = Field(default_factory=list, description="Observations regarding test feasibility or edge cases.")
