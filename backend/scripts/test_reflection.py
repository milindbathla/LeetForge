"""Developer diagnostic script for LeetForge Phase 6 LangGraph Reflection & Self-Correction.

Executes the compiled LangGraph workflow with streaming updates, demonstrating
failure analysis, reflection agent invocation, candidate repair, and re-evaluation.

Usage:
    python backend/scripts/test_reflection.py 1
    python backend/scripts/test_reflection.py 1 --force-bug
"""

import argparse
import sys

from app.agents.reflector import reflect_and_repair as default_reflect_and_repair
from app.agents.solution_generator import generate_solutions as default_generate_solutions
from app.graph.nodes import GraphDependencies
from app.graph.state import create_initial_state
from app.graph.workflow import create_leetforge_workflow
from app.models.reflection import ReflectionResult
from app.models.solution import AlgorithmSolution, SolutionGenerationResult


def _solutions_generator_with_fallback(problem, settings=None, **kwargs):
    """Attempt live Gemini solution generation, with diagnostic reference fallback if API is unavailable."""
    try:
        return default_generate_solutions(problem, settings=settings, **kwargs)
    except Exception as exc:
        print(f"      [NOTICE] Gemini solution generation unavailable ({exc}).", flush=True)
        if problem.problem_id == 1:
            print("      Proceeding with verified reference candidates for Problem #1...", flush=True)
            return SolutionGenerationResult(
                problem_id=1,
                title="Two Sum",
                slug="two-sum",
                brute_force=AlgorithmSolution(
                    approach_name="Brute Force Nested Loops",
                    explanation="Check all index pairs O(n^2)",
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
                    explanation="One-pass hash table complement lookup O(n)",
                    code="""class Solution {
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
};""",
                    time_complexity="O(n)",
                    space_complexity="O(n)",
                ),
                starter_code_used=problem.cpp_starter_code,
                notes=["Reference candidates used due to Gemini API rate limits."],
            )
        raise


def _reflection_with_fallback(problem, current_code, candidate_type, diagnostic, **kwargs):
    """Attempt live Gemini reflection, with diagnostic reference fallback if API quota is exhausted."""
    try:
        return default_reflect_and_repair(
            problem=problem,
            current_code=current_code,
            candidate_type=candidate_type,
            diagnostic=diagnostic,
            **kwargs,
        )
    except Exception as exc:
        print(f"      [NOTICE] Live Gemini reflection agent unavailable ({exc}).", flush=True)
        if problem.problem_id == 1:
            print("      Proceeding with verified reference repaired C++ solution for Problem #1...", flush=True)
            return ReflectionResult(
                root_cause_analysis=(
                    "The candidate implementation returned a static {-1, -1} instead of searching "
                    "for index pairs whose values sum to the target."
                ),
                proposed_fix=(
                    "Implement a one-pass hash map using std::unordered_map to store visited values and their indices. "
                    "For each element nums[i], compute complement = target - nums[i] and query the map."
                ),
                corrected_code="""class Solution {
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
};""",
                confidence="high",
                complexity_notes="Time complexity O(n), Space complexity O(n).",
            )
        raise


def _buggy_solution_generator(base_generator):
    """Decorator injecting a deliberately flawed optimized solution to trigger reflection."""

    def _generator(problem, *args, **kwargs):
        res: SolutionGenerationResult = base_generator(problem, *args, **kwargs)
        buggy_code = (
            "class Solution {\n"
            "public:\n"
            "    vector<int> twoSum(vector<int>& nums, int target) {\n"
            "        // Deliberately incorrect bug injected for reflection diagnostic verification\n"
            "        return {-1, -1};\n"
            "    }\n"
            "};"
        )
        buggy_opt = AlgorithmSolution(
            approach_name="Flawed Initial Implementation (Bug Injected)",
            explanation="Deliberately returns {-1, -1} to exercise the reflection and repair loop.",
            code=buggy_code,
            time_complexity="O(1)",
            space_complexity="O(1)",
        )
        return SolutionGenerationResult(
            problem_id=res.problem_id,
            title=res.title,
            slug=res.slug,
            brute_force=res.brute_force,
            optimized=buggy_opt,
            starter_code_used=res.starter_code_used,
            notes=["Injected deliberate bug into optimized candidate to test self-correction."],
        )

    return _generator


def main() -> None:
    parser = argparse.ArgumentParser(description="LeetForge Phase 6 Reflection Diagnostic")
    parser.add_argument("problem_id", type=int, nargs="?", default=1, help="Numeric LeetCode problem ID (default: 1)")
    parser.add_argument(
        "--force-bug",
        action="store_true",
        help="Inject a deliberately failing candidate into Problem 1 to exercise the self-repair loop.",
    )
    parser.add_argument("--max-repairs", type=int, default=3, help="Maximum repair attempts (default: 3)")
    args = parser.parse_args()

    problem_id = args.problem_id
    force_bug = args.force_bug
    max_repairs = args.max_repairs

    print("=" * 65)
    print("LeetForge Phase 6 — LangGraph Reflection & Self-Correction")
    print("=" * 65)
    print(f"Target Problem ID: {problem_id}")
    print(f"Force Bug Injection: {'ENABLED' if force_bug else 'DISABLED'}")
    print(f"Max Repair Budget:  {max_repairs}")
    print("=" * 65)

    # Set up dependencies
    deps = GraphDependencies(max_repair_attempts=max_repairs)
    deps.generate_solutions_fn = _solutions_generator_with_fallback
    deps.reflect_and_repair_fn = _reflection_with_fallback
    if force_bug:
        deps.generate_solutions_fn = _buggy_solution_generator(deps.generate_solutions_fn)

    workflow = create_leetforge_workflow(deps=deps, max_repair_attempts=max_repairs)
    initial_state = create_initial_state(problem_id, max_repair_attempts=max_repairs)

    final_state = None
    try:
        for update in workflow.stream(initial_state, stream_mode="updates"):
            for node_name, node_output in update.items():
                print(f"\n[Node] {node_name}")
                if node_name == "fetch_problem":
                    prob = node_output.get("problem")
                    err = node_output.get("error")
                    if prob:
                        print(f"  Status:       SUCCESS")
                        print(f"  Title:        {prob.title} (Difficulty: {prob.difficulty})")
                        print(f"  Slug:         {prob.slug}")
                    elif err:
                        print(f"  Status:       FAILED ({err})")

                elif node_name == "generate_solutions":
                    sols = node_output.get("solutions")
                    err = node_output.get("error")
                    if sols:
                        print(f"  Status:       SUCCESS")
                        print(f"  Baseline:     {sols.brute_force.approach_name}")
                        print(f"  Optimized:    {sols.optimized.approach_name}")
                    elif err:
                        print(f"  Status:       FAILED ({err})")

                elif node_name == "generate_tests":
                    tgen = node_output.get("test_generation")
                    if tgen:
                        official = sum(1 for t in tgen.test_cases if t.source == "official_example")
                        ai = sum(1 for t in tgen.test_cases if t.source == "ai_generated")
                        print(f"  Status:       SUCCESS")
                        print(f"  Total Tests:  {len(tgen.test_cases)} (Official: {official}, AI: {ai})")

                elif node_name == "evaluate_candidates":
                    eval_summary = node_output.get("evaluation")
                    if eval_summary:
                        print(f"  Verdict:      {eval_summary.overall_verdict.value}")
                        print(
                            f"  Official:     {eval_summary.official_cases_passed}/"
                            f"{eval_summary.official_cases_evaluated} Passed"
                        )
                        print(
                            f"  Differential: {eval_summary.differential_agreements} Agreements, "
                            f"{eval_summary.differential_mismatches} Mismatches"
                        )

                elif node_name == "analyze_failure":
                    diag = node_output.get("failure_diagnostic")
                    r_status = node_output.get("repair_status")
                    if diag:
                        print(f"  Failure Type: {diag.failure_type.value}")
                        print(f"  Target:       {diag.candidate_type}")
                        print(f"  Repairable:   {diag.is_repairable}")
                        print(f"  Status:       {r_status}")
                        if diag.explanation:
                            print(f"  Details:      {diag.explanation[:120]}")

                elif node_name == "reflect_and_repair":
                    history = node_output.get("repair_history") or []
                    attempts = node_output.get("repair_attempts", 0)
                    if history:
                        last_att = history[-1]
                        print(f"  Attempt:      #{attempts} ({last_att.candidate_type})")
                        print(f"  Status:       {last_att.generation_status}")
                        if last_att.reflection_analysis:
                            print(f"  Root Cause:   {last_att.reflection_analysis[:120]}...")

                elif node_name == "finalize_result":
                    print(f"  Workflow:     {node_output.get('status', 'unknown').upper()}")
                    if node_output.get("error"):
                        print(f"  Error:        {node_output.get('error')}")

            final_state = update

    except Exception as exc:
        print(f"\n[FATAL] Workflow execution failed: {exc}", file=sys.stderr)
        sys.exit(1)

    print("\n" + "=" * 65)
    print("LangGraph Workflow Execution Complete.")
    print("=" * 65)


if __name__ == "__main__":
    main()
