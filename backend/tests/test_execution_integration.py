"""End-to-end integration tests compiling and executing real C++17 solutions using local g++."""

import shutil
import pytest

from app.execution.evaluator import evaluate_problem_solutions
from app.models.evaluation import VerificationVerdict
from app.models.solution import AlgorithmSolution, SolutionGenerationResult
from app.models.test_case import ComparisonStrategy, HarnessContract, TestCase, TestGenerationResult


@pytest.fixture(autouse=True)
def require_local_compiler() -> None:
    """Skip real compilation tests if no C++ compiler is available."""
    if not shutil.which("g++") and not shutil.which("clang++"):
        pytest.skip("No C++ compiler (g++ or clang++) found in local PATH.")


def test_integration_two_sum_real_execution() -> None:
    """Compile and execute real baseline and optimized C++17 solutions for Two Sum."""
    baseline_cpp = """
    class Solution {
    public:
        vector<int> twoSum(vector<int>& nums, int target) {
            for (int i = 0; i < (int)nums.size(); ++i) {
                for (int j = i + 1; j < (int)nums.size(); ++j) {
                    if (nums[i] + nums[j] == target) {
                        return {i, j};
                    }
                }
            }
            return {};
        }
    };
    """

    optimized_cpp = """
    class Solution {
    public:
        vector<int> twoSum(vector<int>& nums, int target) {
            unordered_map<int, int> seen;
            for (int i = 0; i < (int)nums.size(); ++i) {
                int comp = target - nums[i];
                if (seen.find(comp) != seen.end()) {
                    return {seen[comp], i};
                }
                seen[nums[i]] = i;
            }
            return {};
        }
    };
    """

    sol_res = SolutionGenerationResult(
        problem_id=1,
        title="Two Sum",
        slug="two-sum",
        brute_force=AlgorithmSolution(
            approach_name="Nested Loops",
            explanation="Check all pairs",
            code=baseline_cpp,
            time_complexity="O(n^2)",
            space_complexity="O(1)",
        ),
        optimized=AlgorithmSolution(
            approach_name="Hash Map",
            explanation="Hash table lookup",
            code=optimized_cpp,
            time_complexity="O(n)",
            space_complexity="O(n)",
        ),
    )

    contract = HarnessContract(
        problem_id=1,
        method_name="twoSum",
        argument_types=["vector<int>&", "int"],
        return_type="vector<int>",
        comparison_strategy=ComparisonStrategy.ORDER_INSENSITIVE_ARRAY,
    )

    test_res = TestGenerationResult(
        problem_id=1,
        test_cases=[
            TestCase(
                id="tc-1",
                name="Example 1",
                category="official_example",
                input_data="nums = [2,7,11,15], target = 9",
                expected_output="[0, 1]",
                expected_output_status="official",
                source="official_example",
            ),
            TestCase(
                id="tc-2",
                name="Example 2",
                category="official_example",
                input_data="nums = [3,2,4], target = 6",
                expected_output="[1, 2]",
                expected_output_status="official",
                source="official_example",
            ),
            TestCase(
                id="tc-3",
                name="Duplicates Case",
                category="boundary",
                input_data="nums = [3,3], target = 6",
                expected_output="[0, 1]",
                expected_output_status="official",
                source="official_example",
            ),
            TestCase(
                id="tc-4",
                name="AI Test Negative Numbers",
                category="adversarial",
                input_data="nums = [-1,-2,-3,-4,-5], target = -8",
                expected_output="[2, 4]",
                expected_output_status="unverified",
                source="ai_generated",
            ),
        ],
        harness_contract=contract,
    )

    summary = evaluate_problem_solutions(sol_res, test_res)

    assert summary.compilation_errors == 0
    assert summary.official_cases_evaluated == 3
    assert summary.official_cases_passed == 3
    assert summary.differential_agreements == 4
    assert summary.differential_mismatches == 0
    assert summary.overall_verdict == VerificationVerdict.OFFICIAL_EXAMPLES_PASSED


def test_integration_valid_parentheses_real_execution() -> None:
    """Compile and execute real C++17 solution for Valid Parentheses."""
    code_cpp = """
    class Solution {
    public:
        bool isValid(string s) {
            stack<char> st;
            for (char c : s) {
                if (c == '(' || c == '{' || c == '[') {
                    st.push(c);
                } else {
                    if (st.empty()) return false;
                    char top = st.top();
                    st.pop();
                    if (c == ')' && top != '(') return false;
                    if (c == '}' && top != '{') return false;
                    if (c == ']' && top != '[') return false;
                }
            }
            return st.empty();
        }
    };
    """

    sol_res = SolutionGenerationResult(
        problem_id=20,
        title="Valid Parentheses",
        slug="valid-parentheses",
        brute_force=AlgorithmSolution(
            approach_name="Stack",
            explanation="Stack match",
            code=code_cpp,
            time_complexity="O(n)",
            space_complexity="O(n)",
        ),
        optimized=AlgorithmSolution(
            approach_name="Stack",
            explanation="Stack match",
            code=code_cpp,
            time_complexity="O(n)",
            space_complexity="O(n)",
        ),
    )

    contract = HarnessContract(
        problem_id=20,
        method_name="isValid",
        argument_types=["string"],
        return_type="bool",
        comparison_strategy=ComparisonStrategy.EXACT_MATCH,
    )

    test_res = TestGenerationResult(
        problem_id=20,
        test_cases=[
            TestCase(
                id="tc-1",
                name="Example 1",
                category="official_example",
                input_data='s = "()"',
                expected_output="true",
                expected_output_status="official",
                source="official_example",
            ),
            TestCase(
                id="tc-2",
                name="Example 2",
                category="official_example",
                input_data='s = "()[]{}"',
                expected_output="true",
                expected_output_status="official",
                source="official_example",
            ),
            TestCase(
                id="tc-3",
                name="Example 3",
                category="official_example",
                input_data='s = "(]"',
                expected_output="false",
                expected_output_status="official",
                source="official_example",
            ),
        ],
        harness_contract=contract,
    )

    summary = evaluate_problem_solutions(sol_res, test_res)
    assert summary.compilation_errors == 0
    assert summary.official_cases_evaluated == 3
    assert summary.official_cases_passed == 3
    assert summary.overall_verdict == VerificationVerdict.OFFICIAL_EXAMPLES_PASSED


def test_integration_intentionally_buggy_solution_fails() -> None:
    """Verify an intentionally incorrect candidate is caught and flagged as OFFICIAL_EXAMPLE_FAILED."""
    buggy_cpp = """
    class Solution {
    public:
        vector<int> twoSum(vector<int>& nums, int target) {
            // Intentionally broken implementation
            return {-1, -1};
        }
    };
    """

    sol_res = SolutionGenerationResult(
        problem_id=1,
        title="Two Sum",
        slug="two-sum",
        brute_force=AlgorithmSolution(
            approach_name="Buggy",
            explanation="Returns -1,-1",
            code=buggy_cpp,
            time_complexity="O(1)",
            space_complexity="O(1)",
        ),
        optimized=AlgorithmSolution(
            approach_name="Buggy",
            explanation="Returns -1,-1",
            code=buggy_cpp,
            time_complexity="O(1)",
            space_complexity="O(1)",
        ),
    )

    contract = HarnessContract(
        problem_id=1,
        method_name="twoSum",
        argument_types=["vector<int>&", "int"],
        return_type="vector<int>",
        comparison_strategy=ComparisonStrategy.ORDER_INSENSITIVE_ARRAY,
    )

    test_res = TestGenerationResult(
        problem_id=1,
        test_cases=[
            TestCase(
                id="tc-1",
                name="Example 1",
                category="official_example",
                input_data="nums = [2,7,11,15], target = 9",
                expected_output="[0, 1]",
                expected_output_status="official",
                source="official_example",
            ),
        ],
        harness_contract=contract,
    )

    summary = evaluate_problem_solutions(sol_res, test_res)
    assert summary.official_cases_evaluated == 1
    assert summary.official_cases_passed == 0
    assert summary.overall_verdict == VerificationVerdict.OFFICIAL_EXAMPLE_FAILED
