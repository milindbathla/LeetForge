"""Tests for solution, test case, and execution contract Pydantic schemas."""

import pytest
from pydantic import ValidationError

from app.models.solution import AlgorithmSolution, SolutionGenerationResult
from app.models.test_case import (
    ComparisonStrategy,
    HarnessContract,
    TestCase,
    TestGenerationResult,
)


# ---------------------------------------------------------------------------
# Solution Schema Tests
# ---------------------------------------------------------------------------

def test_algorithm_solution_valid_instantiation() -> None:
    """Verify AlgorithmSolution valid creation and default status."""
    sol = AlgorithmSolution(
        approach_name="Hash Map",
        explanation="Use an unordered_map to store complement values.",
        code="class Solution {\npublic:\n    vector<int> twoSum() {}\n};",
        time_complexity="O(n)",
        space_complexity="O(n)",
        key_data_structures=["unordered_map"],
        edge_cases_handled=["Empty array handled"],
    )
    assert sol.approach_name == "Hash Map"
    assert sol.generation_status == "generated_unverified"
    assert "class Solution" in sol.code


def test_algorithm_solution_rejects_empty_fields() -> None:
    """Verify empty string fields raise ValidationError."""
    with pytest.raises(ValidationError):
        AlgorithmSolution(
            approach_name="   ",
            explanation="Explanation",
            code="class Solution {};",
            time_complexity="O(n)",
            space_complexity="O(1)",
        )


def test_algorithm_solution_rejects_missing_class_solution() -> None:
    """Verify code lacking 'class Solution' is rejected."""
    with pytest.raises(ValidationError) as exc:
        AlgorithmSolution(
            approach_name="Baseline",
            explanation="Some explanation",
            code="void solve() { /* no class */ }",
            time_complexity="O(n)",
            space_complexity="O(1)",
        )
    assert "class Solution" in str(exc.value)


def test_algorithm_solution_rejects_standalone_main() -> None:
    """Verify code containing int main() is rejected."""
    with pytest.raises(ValidationError) as exc:
        AlgorithmSolution(
            approach_name="Baseline",
            explanation="Some explanation",
            code="class Solution {}; int main() { return 0; }",
            time_complexity="O(n)",
            space_complexity="O(1)",
        )
    assert "main()" in str(exc.value)


def test_algorithm_solution_strips_markdown_code_fences() -> None:
    """Verify markdown fences are automatically stripped from code."""
    fenced_code = "```cpp\nclass Solution {\npublic:\n    int solve() { return 0; }\n};\n```"
    sol = AlgorithmSolution(
        approach_name="Baseline",
        explanation="Some explanation",
        code=fenced_code,
        time_complexity="O(1)",
        space_complexity="O(1)",
    )
    assert "```" not in sol.code
    assert sol.code.startswith("class Solution")


def test_solution_generation_result_instantiation() -> None:
    """Verify SolutionGenerationResult holds both baseline and optimized candidates."""
    baseline = AlgorithmSolution(
        approach_name="Brute Force",
        explanation="Nested loops",
        code="class Solution { public: void solve() {} };",
        time_complexity="O(n^2)",
        space_complexity="O(1)",
    )
    optimized = AlgorithmSolution(
        approach_name="Hash Map",
        explanation="Single pass",
        code="class Solution { public: void solve() {} };",
        time_complexity="O(n)",
        space_complexity="O(n)",
    )
    result = SolutionGenerationResult(
        problem_id=1,
        title="Two Sum",
        slug="two-sum",
        brute_force=baseline,
        optimized=optimized,
        starter_code_used="class Solution {};",
    )
    assert result.problem_id == 1
    assert result.generation_status == "generated_unverified"
    assert result.brute_force.approach_name == "Brute Force"
    assert result.optimized.approach_name == "Hash Map"


# ---------------------------------------------------------------------------
# Test Case & Harness Contract Tests
# ---------------------------------------------------------------------------

def test_test_case_valid_instantiation() -> None:
    """Verify TestCase valid fields and defaults."""
    tc = TestCase(
        id="case-1",
        name="Small array",
        category="boundary",
        input_data="nums = [1, 2], target = 3",
        expected_output="[0, 1]",
        expected_output_status="unverified",
        source="ai_generated",
    )
    assert tc.id == "case-1"
    assert tc.expected_output_status == "unverified"
    assert tc.source == "ai_generated"


def test_test_case_integrity_rejects_ai_marked_as_official() -> None:
    """Verify integrity violation when AI generated case claims 'official' expected output."""
    with pytest.raises(ValidationError) as exc:
        TestCase(
            id="fake-official",
            name="AI pretending to be official",
            category="normal",
            input_data="nums = [1, 2]",
            expected_output="[0, 1]",
            expected_output_status="official",  # FORBIDDEN for ai_generated source
            source="ai_generated",
        )
    assert "Integrity violation" in str(exc.value)


def test_harness_contract_defaults_and_strategies() -> None:
    """Verify HarnessContract fields and ComparisonStrategy enum."""
    contract = HarnessContract(
        problem_id=1,
        method_name="twoSum",
        argument_types=["vector<int>&", "int"],
        return_type="vector<int>",
        comparison_strategy=ComparisonStrategy.ORDER_INSENSITIVE_ARRAY,
    )
    assert contract.method_name == "twoSum"
    assert contract.comparison_strategy == ComparisonStrategy.ORDER_INSENSITIVE_ARRAY
    assert contract.is_supported_for_execution is True
    assert contract.supports_differential_testing is True


def test_test_generation_result_aggregation() -> None:
    """Verify TestGenerationResult aggregating test cases and harness contract."""
    tc1 = TestCase(
        id="official-1",
        name="Official 1",
        category="official_example",
        input_data="[2, 7], 9",
        expected_output="[0, 1]",
        expected_output_status="official",
        source="official_example",
    )
    res = TestGenerationResult(
        problem_id=1,
        test_cases=[tc1],
        total_cases=1,
        official_count=1,
        ai_generated_count=0,
    )
    assert res.problem_id == 1
    assert len(res.test_cases) == 1
    assert res.official_count == 1
