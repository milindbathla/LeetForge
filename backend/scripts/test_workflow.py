"""Developer diagnostic for live LangGraph workflow orchestration in LeetForge.

Usage:
    python backend/scripts/test_workflow.py [problem_id]
Example:
    python backend/scripts/test_workflow.py 1
"""

import sys
from pathlib import Path

_BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(_BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(_BACKEND_ROOT))

from app.agents.solution_generator import generate_solutions as default_generate_solutions
from app.config import get_settings
from app.graph.state import create_initial_state
from app.graph.workflow import create_leetforge_workflow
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
        raise


def run_workflow_diagnostic(problem_id: int = 1) -> int:
    """Execute the compiled LangGraph workflow with streaming updates and structured reporting."""
    print("=" * 65, flush=True)
    print(f"LeetForge Phase 5 -- LangGraph Workflow Diagnostic (#{problem_id})", flush=True)
    print("=" * 65, flush=True)

    settings = get_settings()
    workflow = create_leetforge_workflow(
        generate_solutions_fn=_solutions_generator_with_fallback,
        settings=settings,
        enable_checkpointing=True,
    )

    initial_state = create_initial_state(problem_id)
    thread_id = f"diagnostic-problem-{problem_id}"
    config = {"configurable": {"thread_id": thread_id}}

    accumulated_state = dict(initial_state)

    try:
        # Stream workflow node updates (single execution invocation)
        for chunk in workflow.stream(initial_state, config=config, stream_mode="updates"):
            for node_name, node_update in chunk.items():
                accumulated_state.update(node_update)

                print(f"\n[Node] {node_name}", flush=True)

                if node_name == "fetch_problem":
                    prob = node_update.get("problem")
                    if prob:
                        print(f"  Status:       success", flush=True)
                        print(f"  Title:        {prob.title} ({prob.difficulty})", flush=True)
                        print(f"  Slug:         {prob.slug}", flush=True)
                    else:
                        print(f"  Status:       failed", flush=True)
                        print(f"  Error:        {node_update.get('error')}", flush=True)

                elif node_name == "generate_solutions":
                    sols = node_update.get("solutions")
                    if sols:
                        print(f"  Status:       success", flush=True)
                        print(f"  Baseline:     {sols.brute_force.approach_name}", flush=True)
                        print(f"  Optimized:    {sols.optimized.approach_name}", flush=True)
                    else:
                        print(f"  Status:       failed", flush=True)
                        print(f"  Error:        {node_update.get('error')}", flush=True)

                elif node_name == "generate_tests":
                    tg = node_update.get("test_generation")
                    if tg:
                        print(f"  Status:       success", flush=True)
                        print(f"  Total Tests:  {len(tg.test_cases)}", flush=True)
                        print(f"  Official:     {tg.official_count}", flush=True)
                        print(f"  AI Cases:     {tg.ai_generated_count}", flush=True)
                        for note in node_update.get("warnings") or []:
                            if "UNAVAILABLE" in note:
                                print(f"  Notice:       {note}", flush=True)
                    else:
                        print(f"  Status:       failed", flush=True)
                        print(f"  Error:        {node_update.get('error')}", flush=True)

                elif node_name == "evaluate_candidates":
                    eval_summary = node_update.get("evaluation")
                    if eval_summary:
                        print(f"  Status:       completed", flush=True)
                        base_comp = eval_summary.baseline_report.compilation if eval_summary.baseline_report else None
                        opt_comp = eval_summary.optimized_report.compilation if eval_summary.optimized_report else None
                        base_ok = "SUCCESS" if (base_comp and base_comp.success) else "FAILED"
                        opt_ok = "SUCCESS" if (opt_comp and opt_comp.success) else "FAILED"
                        print(f"  Compilation:  Baseline [{base_ok}], Optimized [{opt_ok}]", flush=True)
                        print(
                            f"  Official:     {eval_summary.official_cases_passed}/{eval_summary.official_cases_evaluated} Passed",
                            flush=True,
                        )
                        print(f"  Differential: {eval_summary.differential_agreements} Agreements, {eval_summary.differential_mismatches} Mismatches", flush=True)
                    else:
                        print(f"  Status:       failed", flush=True)
                        print(f"  Error:        {node_update.get('error')}", flush=True)

                elif node_name == "finalize_result":
                    print(f"  Workflow Status:    {node_update.get('status', '').upper()}", flush=True)
                    eval_rep = accumulated_state.get("evaluation")
                    if eval_rep:
                        print(f"  Evaluation Verdict: {eval_rep.overall_verdict.value.upper()}", flush=True)
                        print(f"  Assessment:         {eval_rep.confidence_assessment}", flush=True)
                    if node_update.get("error"):
                        print(f"  Error:              {node_update.get('error')}", flush=True)

        print("\n" + "=" * 65, flush=True)
        print("LangGraph Workflow Execution Complete.", flush=True)
        print("=" * 65, flush=True)
        return 0

    except Exception as exc:
        print(f"\n[ERROR] Workflow diagnostic failed: {exc}", file=sys.stderr, flush=True)
        return 1


if __name__ == "__main__":
    pid = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    sys.exit(run_workflow_diagnostic(pid))
