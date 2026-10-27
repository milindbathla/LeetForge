"""Diagnostic script to verify LeetCode problem retrieval and parsing.

Usage:
    python backend/scripts/test_leetcode.py [problem_id]
Example:
    python backend/scripts/test_leetcode.py 1
    python backend/scripts/test_leetcode.py 20
"""

import sys
from pathlib import Path

# Ensure backend root is in sys.path
_BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(_BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(_BACKEND_ROOT))

from app.leetcode.client import get_problem
from app.leetcode.exceptions import (
    InvalidProblemIDError,
    LeetCodeError,
    ProblemNotFoundError,
)


def run_diagnostic(problem_id: int = 1) -> int:
    """Run live LeetCode retrieval diagnostic for the specified problem ID."""
    print("=" * 65)
    print(f"LeetForge Phase 2 -- LeetCode Ingestion Diagnostic (Problem {problem_id})")
    print("=" * 65)

    try:
        print(f"Fetching and parsing LeetCode Problem #{problem_id}...")
        problem = get_problem(problem_id)

        print("\n[SUCCESS] Problem Ingestion Succeeded!")
        print(f"  Title:            {problem.title}")
        print(f"  Slug:             {problem.slug}")
        print(f"  Difficulty:       {problem.difficulty}")
        print(f"  Source URL:       {problem.source_url}")
        print(f"  Paid Only:        {problem.is_paid_only}")
        print(f"  Topic Tags:       {', '.join(problem.topic_tags) or 'None'}")
        print(f"  Constraints ({len(problem.constraints)}):")
        for c in problem.constraints:
            print(f"    - {c}")

        print(f"  Examples ({len(problem.examples)}):")
        for idx, ex in enumerate(problem.examples, 1):
            print(f"    Example {idx}:")
            print(f"      Input:       {ex.input}")
            print(f"      Output:      {ex.output}")
            if ex.explanation:
                print(f"      Explanation: {ex.explanation[:80]}...")

        print("\n  C++ Starter Code:")
        if problem.cpp_starter_code:
            for line in problem.cpp_starter_code.splitlines()[:10]:
                print(f"    {line}")
            if len(problem.cpp_starter_code.splitlines()) > 10:
                print("    ...")
        else:
            print("    [None found]")

        print("\n  Description (Preview):")
        preview = problem.description_text[:250].replace("\n", " ")
        print(f"    {preview}...")

        print("=" * 65)
        return 0

    except InvalidProblemIDError as exc:
        print(f"\n[ERROR] Invalid problem ID: {exc}")
        print("=" * 65)
        return 1

    except ProblemNotFoundError as exc:
        print(f"\n[ERROR] Problem not found: {exc}")
        print("=" * 65)
        return 1

    except LeetCodeError as exc:
        print(f"\n[ERROR] LeetCode retrieval failed: {exc}")
        print("=" * 65)
        return 1

    except Exception as exc:
        print(f"\n[ERROR] Unexpected error: {exc}")
        print("=" * 65)
        return 1


if __name__ == "__main__":
    target_id = 1
    if len(sys.argv) > 1:
        try:
            target_id = int(sys.argv[1])
        except ValueError:
            print(f"[ERROR] Invalid argument: '{sys.argv[1]}' is not an integer problem ID.")
            sys.exit(1)

    sys.exit(run_diagnostic(target_id))
