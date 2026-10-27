"""Deterministic end-to-end verification script for Two Sum C++ candidates.

Executes:
1. Valid baseline (brute-force O(n^2)) + Valid optimized (hash map O(n))
   -> Must compile and PASS all 3 official examples (3/3).
2. Intentionally buggy solution (always returns {0, 0})
   -> Must compile and FAIL official examples.
"""

import sys
from pathlib import Path

_BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(_BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(_BACKEND_ROOT))

from app.execution.evaluator import evaluate_problem_solutions
from app.execution.serializers import parse_cpp_parameter_decl, split_cpp_params
from app.models.evaluation import VerificationVerdict
from app.models.solution import AlgorithmSolution, SolutionGenerationResult
from app.models.test_case import ComparisonStrategy, HarnessContract, TestCase, TestGenerationResult


def run_deterministic_verification() -> bool:
    print("=" * 65)
    print("LeetForge Phase 4: Deterministic End-to-End Verification")
    print("=" * 65)

    starter_sig = "vector<int> twoSum(vector<int>& nums, int target)"
    parsed_args = [parse_cpp_parameter_decl(a)[0] for a in split_cpp_params("vector<int>& nums, int target")]

    contract = HarnessContract(
        problem_id=1,
        method_name="twoSum",
        argument_types=parsed_args,  # ['vector<int>&', 'int']
        return_type="vector<int>",
        comparison_strategy=ComparisonStrategy.ORDER_INSENSITIVE_ARRAY,
        is_supported_for_execution=True,
    )

    official_test_cases = [
        TestCase(
            id="official-1",
            name="Official Example 1",
            category="official_example",
            input_data="nums = [2,7,11,15], target = 9",
            expected_output="[0,1]",
            expected_output_status="official",
            source="official_example",
        ),
        TestCase(
            id="official-2",
            name="Official Example 2",
            category="official_example",
            input_data="nums = [3,2,4], target = 6",
            expected_output="[1,2]",
            expected_output_status="official",
            source="official_example",
        ),
        TestCase(
            id="official-3",
            name="Official Example 3",
            category="official_example",
            input_data="nums = [3,3], target = 6",
            expected_output="[0,1]",
            expected_output_status="official",
            source="official_example",
        ),
    ]

    test_res = TestGenerationResult(
        problem_id=1,
        test_cases=official_test_cases,
        total_cases=3,
        official_count=3,
        ai_generated_count=0,
        harness_contract=contract,
    )

    # 1. Valid Solutions
    print("\n[PART 1] Evaluating Valid Brute-Force and Hash-Map Candidates...")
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

    valid_solutions = SolutionGenerationResult(
        problem_id=1,
        title="Two Sum",
        slug="two-sum",
        brute_force=AlgorithmSolution(
            approach_name="Brute Force Nested Loops",
            explanation="Check all index pairs",
            code=baseline_cpp,
            time_complexity="O(n^2)",
            space_complexity="O(1)",
        ),
        optimized=AlgorithmSolution(
            approach_name="One-Pass Hash Map",
            explanation="Store seen numbers in hash table",
            code=optimized_cpp,
            time_complexity="O(n)",
            space_complexity="O(n)",
        ),
    )

    valid_eval = evaluate_problem_solutions(valid_solutions, test_res)

    base_comp = valid_eval.baseline_report.compilation
    opt_comp = valid_eval.optimized_report.compilation
    print(f"  Baseline Compilation:  {'SUCCESS' if base_comp.success else 'FAILED'}")
    print(f"  Optimized Compilation: {'SUCCESS' if opt_comp.success else 'FAILED'}")
    print(f"  Official Examples:     {valid_eval.official_cases_passed}/{valid_eval.official_cases_evaluated} PASSED")
    print(f"  Overall Verdict:       {valid_eval.overall_verdict.value.upper()}")
    print(f"  Confidence:            {valid_eval.confidence_assessment}")

    if not (base_comp.success and opt_comp.success and valid_eval.official_cases_passed == 3):
        print("FAILED: Valid solutions did not pass all official examples!")
        return False

    # 2. Intentionally Incorrect Candidate
    print("\n[PART 2] Evaluating Intentionally Buggy Candidate...")
    buggy_cpp = """
    class Solution {
    public:
        vector<int> twoSum(vector<int>& nums, int target) {
            // Buggy: Always returns incorrect indices
            return {999, 999};
        }
    };
    """

    buggy_solutions = SolutionGenerationResult(
        problem_id=1,
        title="Two Sum",
        slug="two-sum",
        brute_force=AlgorithmSolution(
            approach_name="Brute Force Nested Loops",
            explanation="Check all index pairs",
            code=baseline_cpp,
            time_complexity="O(n^2)",
            space_complexity="O(1)",
        ),
        optimized=AlgorithmSolution(
            approach_name="Intentionally Buggy Implementation",
            explanation="Always returns bogus {999, 999}",
            code=buggy_cpp,
            time_complexity="O(1)",
            space_complexity="O(1)",
        ),
    )

    buggy_eval = evaluate_problem_solutions(buggy_solutions, test_res)
    print(f"  Buggy Compilation:     {'SUCCESS' if buggy_eval.optimized_report.compilation.success else 'FAILED'}")
    print(f"  Official Examples:     {buggy_eval.official_cases_passed}/{buggy_eval.official_cases_evaluated} Passed")
    print(f"  Overall Verdict:       {buggy_eval.overall_verdict.value.upper()}")
    print(f"  Confidence:            {buggy_eval.confidence_assessment}")

    if buggy_eval.overall_verdict != VerificationVerdict.OFFICIAL_EXAMPLE_FAILED:
        print("FAILED: Evaluator failed to catch the intentionally buggy solution!")
        return False

    print("\n" + "=" * 65)
    print("Deterministic End-to-End Verification PASSED successfully!")
    print("=" * 65)
    return True


if __name__ == "__main__":
    success = run_deterministic_verification()
    sys.exit(0 if success else 1)
