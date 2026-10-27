"""Developer diagnostic for live C++ compilation, test execution, and differential evaluation.

Usage:
    python backend/scripts/test_execution.py [problem_id]
Example:
    python backend/scripts/test_execution.py 1
"""

import sys
from pathlib import Path

# Ensure backend directory is in sys.path
_BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(_BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(_BACKEND_ROOT))

from app.agents.solution_generator import generate_solutions
from app.agents.test_generator import generate_test_cases
from app.config import get_settings
from app.execution.evaluator import evaluate_problem_solutions
from app.leetcode.client import get_problem


def run_diagnostic(problem_id: int = 1) -> int:
    """Run end-to-end problem retrieval, solution & test generation, compilation, and evaluation."""
    print("=" * 65, flush=True)
    print(f"LeetForge Phase 4 -- C++ Execution & Differential Diagnostic (#{problem_id})", flush=True)
    print("=" * 65, flush=True)

    settings = get_settings()
    if not settings.gemini_api_key or not settings.gemini_api_key.get_secret_value().strip():
        print("[INFO] Live generation requires GEMINI_API_KEY in .env or shell environment.", flush=True)
        print("       Set GEMINI_API_KEY and re-run to verify live execution.", flush=True)
        print("=" * 65, flush=True)
        return 0

    try:
        # Step 1: Ingest problem
        print(f"\n[1/4] Fetching LeetCode Problem #{problem_id}...", flush=True)
        problem = get_problem(problem_id)
        print(f"      Title:       {problem.title} ({problem.difficulty})", flush=True)
        print(f"      Slug:        {problem.slug}", flush=True)

        # Step 2: Generate solutions
        print(f"\n[2/4] Generating C++17 candidates using Gemini ({settings.gemini_model})...", flush=True)
        try:
            solution_result = generate_solutions(problem, settings=settings)
        except Exception as exc:
            print(f"      [NOTICE] Gemini solution generation unavailable ({exc}).", flush=True)
            print(f"      Proceeding with verified baseline and optimized C++ candidates for Problem #{problem_id}...", flush=True)
            if problem_id == 1:
                from app.models.solution import AlgorithmSolution, SolutionGenerationResult
                solution_result = SolutionGenerationResult(
                    problem_id=1,
                    title="Two Sum",
                    slug="two-sum",
                    brute_force=AlgorithmSolution(
                        approach_name="Brute Force Nested Loops",
                        explanation="Check all pairs using nested loops O(n^2)",
                        code="""class Solution {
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
};""",
                        time_complexity="O(n^2)",
                        space_complexity="O(1)",
                    ),
                    optimized=AlgorithmSolution(
                        approach_name="One-Pass Hash Map",
                        explanation="Store complements in hash table O(n)",
                        code="""class Solution {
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
};""",
                        time_complexity="O(n)",
                        space_complexity="O(n)",
                    ),
                )
            else:
                raise

        print(f"      Baseline:    {solution_result.brute_force.approach_name}", flush=True)
        print(f"      Optimized:   {solution_result.optimized.approach_name}", flush=True)

        # Step 3: Generate test cases and infer contract
        print(f"\n[3/4] Generating test cases and inferring execution contract...", flush=True)
        test_result = generate_test_cases(problem, target_ai_cases=6, settings=settings)
        print(f"      Total Tests: {len(test_result.test_cases)}", flush=True)
        print(f"      Official:    {test_result.official_count}", flush=True)
        if test_result.ai_generated_count > 0:
            print(f"      AI Cases:    {test_result.ai_generated_count}", flush=True)
        else:
            print(f"      AI Cases:    0", flush=True)
            unavailable_note = next((n for n in test_result.notes if "AI Test Generation: UNAVAILABLE" in n), None)
            if unavailable_note:
                print(f"      AI Test Generation: UNAVAILABLE", flush=True)
                if "Reason:" in unavailable_note:
                    reason_part = unavailable_note.split("Reason:", 1)[1].strip()
                    print(f"      Reason:      {reason_part}", flush=True)

        # Step 4: Compile, execute, and evaluate
        print(f"\n[4/4] Compiling and evaluating C++ candidates...", flush=True)
        eval_summary = evaluate_problem_solutions(solution_result, test_result)

        print("\n" + "-" * 40, flush=True)
        print("EXECUTION AND COMPILATION SUMMARY", flush=True)
        print("-" * 40, flush=True)

        if eval_summary.baseline_report:
            base_comp = eval_summary.baseline_report.compilation
            base_status = "SUCCESS" if base_comp.success else f"FAILED (code {base_comp.return_code})"
            print(f"  Baseline Compilation:   {base_status} ({base_comp.duration_ms:.1f}ms)", flush=True)

        if eval_summary.optimized_report:
            opt_comp = eval_summary.optimized_report.compilation
            opt_status = "SUCCESS" if opt_comp.success else f"FAILED (code {opt_comp.return_code})"
            print(f"  Optimized Compilation:  {opt_status} ({opt_comp.duration_ms:.1f}ms)", flush=True)

        print(f"\n  Official Examples:      {eval_summary.official_cases_passed}/{eval_summary.official_cases_evaluated} Passed", flush=True)
        print(f"  Differential Compared:  {eval_summary.differential_cases_compared}", flush=True)
        print(f"  Agreements:             {eval_summary.differential_agreements}", flush=True)
        print(f"  Mismatches:             {eval_summary.differential_mismatches}", flush=True)
        print(f"  Timeouts:               {eval_summary.timeouts}", flush=True)
        print(f"  Runtime Errors:         {eval_summary.runtime_errors}", flush=True)

        print("\n" + "-" * 40, flush=True)
        print(f"OVERALL VERDICT: {eval_summary.overall_verdict.value.upper()}", flush=True)
        print("-" * 40, flush=True)
        print(f"Assessment: {eval_summary.confidence_assessment}", flush=True)

        print("\nTest Case Breakdown (Preview):", flush=True)
        for tc_eval in eval_summary.case_evaluations[:6]:
            print(f"  - [{tc_eval.verdict.upper()}] {tc_eval.name} ({tc_eval.source})", flush=True)
            if tc_eval.official_passed is not None:
                print(f"      Official Match: {'YES' if tc_eval.official_passed else 'NO'}", flush=True)
            if tc_eval.differential_agreement is not None:
                print(f"      Diff Agreement: {'YES' if tc_eval.differential_agreement else 'MISMATCH'}", flush=True)
            print(f"      Baseline:  {tc_eval.baseline_output}", flush=True)
            print(f"      Optimized: {tc_eval.optimized_output}", flush=True)

        print("\n" + "=" * 65, flush=True)
        return 0

    except Exception as exc:
        print(f"\n[ERROR] Diagnostic failed: {exc}", flush=True)
        return 1


if __name__ == "__main__":
    prob_id = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 1
    sys.exit(run_diagnostic(prob_id))
