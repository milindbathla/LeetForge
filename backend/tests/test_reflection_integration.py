"""Deterministic offline end-to-end integration test with real C++ compilation and execution.

Exercises the complete LangGraph reflection and self-correction loop:
1. Ingests Problem #1 (Two Sum).
2. Deliberately starts with a flawed optimized candidate (returns {-1, -1}).
3. Real C++ harness generation and g++ compilation.
4. Real subprocess execution fails on official examples (0/3 passed).
5. Deterministic failure analysis detects OFFICIAL_EXAMPLE_MISMATCH targeting optimized.
6. Reflector generates a correct C++17 hash map implementation.
7. Evaluator re-compiles with g++, re-executes tests, and passes 3/3 official examples.
8. Differential agreement is verified with baseline brute force.
"""

import shutil
from unittest.mock import MagicMock
import pytest

from app.graph.nodes import GraphDependencies
from app.graph.workflow import create_leetforge_workflow
from app.leetcode.schemas import LeetCodeProblem, ProblemExample
from app.models.evaluation import VerificationVerdict
from app.models.reflection import ReflectionResult
from app.models.solution import AlgorithmSolution, SolutionGenerationResult
from app.models.test_case import HarnessContract, TestCase, TestGenerationResult


@pytest.fixture(autouse=True)
def require_local_compiler(monkeypatch) -> None:
    """Skip real compilation tests if no C++ compiler is available and enable execution."""
    if not shutil.which("g++") and not shutil.which("clang++"):
        pytest.skip("No C++ compiler (g++ or clang++) found in local PATH.")
    monkeypatch.setenv("ENABLE_CODE_EXECUTION", "true")
    from app.config import get_settings
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_deterministic_reflection_loop_heals_flawed_solution() -> None:
    """Verify that a flawed C++ candidate is diagnosed, repaired, re-compiled, and passed end-to-end."""
    problem = LeetCodeProblem(
        problem_id=1,
        slug="two-sum",
        title="Two Sum",
        difficulty="Easy",
        description="Given an array of integers nums and an integer target, return indices of the two numbers...",
        examples=[
            ProblemExample(input_text="nums = [2,7,11,15], target = 9", output_text="[0,1]"),
            ProblemExample(input_text="nums = [3,2,4], target = 6", output_text="[1,2]"),
            ProblemExample(input_text="nums = [3,3], target = 6", output_text="[0,1]"),
        ],
        constraints=["2 <= nums.length <= 10^4", "-10^9 <= nums[i] <= 10^9", "-10^9 <= target <= 10^9"],
        cpp_starter_code="class Solution {\npublic:\n    vector<int> twoSum(vector<int>& nums, int target) {\n        \n    }\n};",
    )

    # Valid baseline brute force implementation
    baseline_code = """
#include <vector>
using namespace std;

class Solution {
public:
    vector<int> twoSum(vector<int>& nums, int target) {
        int n = nums.size();
        for (int i = 0; i < n; ++i) {
            for (int j = i + 1; j < n; ++j) {
                if (nums[i] + nums[j] == target) {
                    return {i, j};
                }
            }
        }
        return {};
    }
};
"""

    # Deliberately flawed optimized implementation that always returns {-1, -1}
    buggy_optimized_code = """
#include <vector>
using namespace std;

class Solution {
public:
    vector<int> twoSum(vector<int>& nums, int target) {
        // Deliberately incorrect implementation
        return {-1, -1};
    }
};
"""

    # Corrected optimized implementation using one-pass hash map
    corrected_optimized_code = """
#include <vector>
#include <unordered_map>
using namespace std;

class Solution {
public:
    vector<int> twoSum(vector<int>& nums, int target) {
        unordered_map<int, int> seen;
        for (int i = 0; i < (int)nums.size(); ++i) {
            int complement = target - nums[i];
            auto it = seen.find(complement);
            if (it != seen.end()) {
                return {it->second, i};
            }
            seen[nums[i]] = i;
        }
        return {};
    }
};
"""

    initial_solutions = SolutionGenerationResult(
        problem_id=1,
        title="Two Sum",
        slug="two-sum",
        brute_force=AlgorithmSolution(
            approach_name="Brute Force Nested Loops",
            explanation="Check all pairs",
            code=baseline_code,
            time_complexity="O(n^2)",
            space_complexity="O(1)",
        ),
        optimized=AlgorithmSolution(
            approach_name="Flawed Hash Map Candidate",
            explanation="Initial flawed candidate",
            code=buggy_optimized_code,
            time_complexity="O(1)",
            space_complexity="O(1)",
        ),
        starter_code_used=problem.cpp_starter_code,
    )

    test_cases = [
        TestCase(
            id="tc_1",
            name="Example 1",
            category="official_example",
            source="official_example",
            expected_output_status="official",
            input_data="nums = [2,7,11,15], target = 9",
            expected_output="[0, 1]",
        ),
        TestCase(
            id="tc_2",
            name="Example 2",
            category="official_example",
            source="official_example",
            expected_output_status="official",
            input_data="nums = [3,2,4], target = 6",
            expected_output="[1, 2]",
        ),
        TestCase(
            id="tc_3",
            name="Example 3",
            category="official_example",
            source="official_example",
            expected_output_status="official",
            input_data="nums = [3,3], target = 6",
            expected_output="[0, 1]",
        ),
    ]

    harness_contract = HarnessContract(
        problem_id=1,
        class_name="Solution",
        method_name="twoSum",
        argument_types=["vector<int>", "int"],
        return_type="vector<int>",
        is_supported_for_execution=True,
    )

    test_gen = TestGenerationResult(
        problem_id=1,
        test_cases=test_cases,
        harness_contract=harness_contract,
    )

    # Mock reflection agent synthesizing the correct code
    mock_reflector = MagicMock(
        return_value=ReflectionResult(
            root_cause_analysis="Initial candidate hardcoded {-1, -1} instead of computing valid indices.",
            proposed_fix="Use an unordered_map to store numbers and indices for O(n) one-pass lookup.",
            corrected_code=corrected_optimized_code,
            confidence="high",
        )
    )

    deps = GraphDependencies(
        fetch_problem_fn=lambda pid: problem,
        generate_solutions_fn=lambda p, **kw: initial_solutions,
        generate_tests_fn=lambda p, **kw: test_gen,
        reflect_and_repair_fn=mock_reflector,
        max_repair_attempts=2,
    )

    workflow = create_leetforge_workflow(deps=deps, max_repair_attempts=2)
    final_state = workflow.invoke({"problem_id": 1, "max_repair_attempts": 2})

    # Assertions
    assert final_state["status"] == "completed"
    assert final_state["repair_attempts"] == 1
    assert len(final_state["repair_history"]) == 1

    repair = final_state["repair_history"][0]
    assert repair.generation_status == "success"
    assert repair.is_improvement is True
    assert repair.is_regression is False
    assert repair.official_cases_passed == 3
    assert repair.official_cases_evaluated == 3

    evaluation = final_state["evaluation"]
    assert evaluation is not None
    assert evaluation.overall_verdict == VerificationVerdict.OFFICIAL_EXAMPLES_PASSED
    assert evaluation.official_cases_passed == 3
    assert evaluation.differential_agreements == 3
    assert evaluation.differential_mismatches == 0

    # Ensure reflection agent was called once
    mock_reflector.assert_called_once()
