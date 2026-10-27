"""Developer diagnostic for live solution and test generation.

Usage:
    python backend/scripts/test_generation.py [problem_id]
Example:
    python backend/scripts/test_generation.py 1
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
from app.leetcode.client import get_problem


def run_diagnostic(problem_id: int = 1) -> int:
    """Run end-to-end live generation diagnostic for a LeetCode problem."""
    print("=" * 65)
    print(f"LeetForge Phase 3 -- Solution & Test Generation (Problem #{problem_id})")
    print("=" * 65)

    settings = get_settings()
    if not settings.gemini_api_key or not settings.gemini_api_key.get_secret_value().strip():
        print("[INFO] Live generation requires GEMINI_API_KEY in .env or shell environment.")
        print("       Set GEMINI_API_KEY and re-run to verify live generation.")
        print("=" * 65)
        return 0

    try:
        # Step 1: Ingest problem
        print(f"\n[1/3] Fetching LeetCode Problem #{problem_id}...")
        problem = get_problem(problem_id)
        print(f"      Title:      {problem.title} ({problem.difficulty})")
        print(f"      Slug:       {problem.slug}")
        print(f"      Examples:   {len(problem.examples)}")
        print(f"      Constraints:{len(problem.constraints)}")

        # Step 2: Generate solutions
        print(f"\n[2/3] Generating C++17 solutions using Gemini ({settings.gemini_model})...")
        solution_result = generate_solutions(problem, settings=settings)

        print("\n--- Baseline Candidate (Unverified Reference) ---")
        print(f"  Approach:       {solution_result.brute_force.approach_name}")
        print(f"  Claimed Time:   {solution_result.brute_force.time_complexity}")
        print(f"  Claimed Space:  {solution_result.brute_force.space_complexity}")
        print(f"  Explanation:    {solution_result.brute_force.explanation[:120]}...")
        print("  Code (preview):")
        for line in solution_result.brute_force.code.splitlines()[:6]:
            print(f"    {line}")
        print("    ...")

        print("\n--- Optimized Candidate ---")
        print(f"  Approach:       {solution_result.optimized.approach_name}")
        print(f"  Claimed Time:   {solution_result.optimized.time_complexity}")
        print(f"  Claimed Space:  {solution_result.optimized.space_complexity}")
        print(f"  Explanation:    {solution_result.optimized.explanation[:120]}...")
        print("  Code (preview):")
        for line in solution_result.optimized.code.splitlines()[:6]:
            print(f"    {line}")
        print("    ...")

        # Step 3: Generate test cases
        print("\n[3/3] Generating test cases and execution contract...")
        test_result = generate_test_cases(problem, count=6, settings=settings)

        print(f"      Total Tests:     {test_result.total_cases}")
        print(f"      Official Cases:  {test_result.official_count}")
        print(f"      AI Synthesized:  {test_result.ai_generated_count}")

        print("\n--- Test Suite Preview ---")
        for tc in test_result.test_cases[:5]:
            status_tag = f"[{tc.expected_output_status.upper()}]"
            print(f"  [{tc.category:<16}] {tc.name} {status_tag}")
            print(f"     Input:    {tc.input_data[:60]}")
            if tc.expected_output:
                print(f"     Expected: {tc.expected_output[:40]}")

        if test_result.harness_contract:
            c = test_result.harness_contract
            print("\n--- Shared Harness Contract ---")
            print(f"  Method:       {c.method_name}({', '.join(c.argument_types)}) -> {c.return_type}")
            print(f"  Strategy:     {c.comparison_strategy.value}")
            print(f"  Supported:    {c.is_supported_for_execution}")

        print("\n" + "=" * 65)
        print("STATUS: GENERATED -- NOT YET EXECUTION VERIFIED")
        print("Note: Output correctness will be verified during Phase 4 (C++ Execution).")
        print("=" * 65)
        return 0

    except Exception as exc:
        print(f"\n[ERROR] Generation diagnostic failed: {exc}")
        print("=" * 65)
        return 1


if __name__ == "__main__":
    target_id = 1
    if len(sys.argv) > 1:
        try:
            target_id = int(sys.argv[1])
        except ValueError:
            print(f"[ERROR] Invalid argument: '{sys.argv[1]}' must be an integer.")
            sys.exit(1)

    sys.exit(run_diagnostic(target_id))
