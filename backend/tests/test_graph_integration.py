"""Deterministic integration test executing real C++17 compilation through LangGraph (Test Group V)."""

import shutil

import pytest

from app.graph.state import create_initial_state
from app.graph.workflow import create_leetforge_workflow
from app.leetcode.schemas import ProblemExample, LeetCodeProblem
from app.models.evaluation import VerificationVerdict
from app.models.solution import AlgorithmSolution, SolutionGenerationResult
from app.models.test_case import ComparisonStrategy, HarnessContract, TestCase, TestGenerationResult


@pytest.fixture(autouse=True)
def require_local_gpp(monkeypatch) -> None:
    """Skip real compilation tests if g++ is not available locally and enable execution."""
    if not shutil.which("g++"):
        pytest.skip("g++ not available in local PATH.")
    monkeypatch.setenv("ENABLE_CODE_EXECUTION", "true")
    from app.config import get_settings
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
def two_sum_fixtures():
    """Provide realistic LeetCode Problem, C++ solutions, and test suite for Two Sum."""
    problem = LeetCodeProblem(
        problem_id=1,
        title="Two Sum",
        slug="two-sum",
        difficulty="Easy",
        description_text="Given an array of integers nums and an integer target, return indices.",
        description_html="<p>Given an array of integers nums...</p>",
        examples=[
            ProblemExample(example_number=1, input="nums = [2,7,11,15], target = 9", output="[0,1]"),
            ProblemExample(example_number=2, input="nums = [3,2,4], target = 6", output="[1,2]"),
            ProblemExample(example_number=3, input="nums = [3,3], target = 6", output="[0,1]"),
        ],
        constraints=["2 <= nums.length <= 10^4"],
        cpp_starter_code="class Solution { public: vector<int> twoSum(vector<int>& nums, int target) {} };",
    )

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
            approach_name="Nested Loops",
            explanation="Brute force O(n^2)",
            code=baseline_cpp,
            time_complexity="O(n^2)",
            space_complexity="O(1)",
        ),
        optimized=AlgorithmSolution(
            approach_name="Hash Map",
            explanation="One-pass hash table O(n)",
            code=optimized_cpp,
            time_complexity="O(n)",
            space_complexity="O(n)",
        ),
    )

    test_cases = [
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

    test_generation = TestGenerationResult(
        problem_id=1,
        test_cases=test_cases,
        total_cases=3,
        official_count=3,
        ai_generated_count=0,
        harness_contract=HarnessContract(
            problem_id=1,
            method_name="twoSum",
            argument_types=["vector<int>&", "int"],
            return_type="vector<int>",
            comparison_strategy=ComparisonStrategy.ORDER_INSENSITIVE_ARRAY,
            is_supported_for_execution=True,
        ),
    )

    return problem, valid_solutions, test_generation


def test_deterministic_langgraph_two_sum_execution(two_sum_fixtures) -> None:
    """Verify end-to-end LangGraph execution with real C++ compilation and evaluation."""
    problem, valid_solutions, test_generation = two_sum_fixtures

    # Build workflow injecting mocked retrieval and generation, but using REAL evaluate_fn
    workflow = create_leetforge_workflow(
        fetch_problem_fn=lambda pid: problem,
        generate_solutions_fn=lambda prob, **kw: valid_solutions,
        generate_tests_fn=lambda prob, **kw: test_generation,
        # Real evaluate_problem_solutions is used by default
        enable_checkpointing=True,
    )

    initial_state = create_initial_state(1)
    config = {"configurable": {"thread_id": "test-two-sum-live-exec"}}
    final_state = workflow.invoke(initial_state, config=config)

    # 1. State and status checks
    assert final_state["status"] == "completed"
    assert final_state["current_stage"] == "finalize_result"
    assert final_state["error"] is None

    # 2. Evaluation checks (real compilation and execution)
    eval_summary = final_state["evaluation"]
    assert eval_summary is not None
    assert eval_summary.compilation_errors == 0
    assert eval_summary.baseline_report.compilation.success is True
    assert eval_summary.optimized_report.compilation.success is True
    assert eval_summary.official_cases_evaluated == 3
    assert eval_summary.official_cases_passed == 3
    assert eval_summary.differential_cases_compared == 3
    assert eval_summary.differential_agreements == 3
    assert eval_summary.differential_mismatches == 0
    assert eval_summary.overall_verdict == VerificationVerdict.OFFICIAL_EXAMPLES_PASSED


def test_deterministic_langgraph_buggy_solution_caught_as_evaluation_failure(two_sum_fixtures) -> None:
    """Verify an algorithmically incorrect candidate produces OFFICIAL_EXAMPLE_FAILED without failing the graph."""
    problem, valid_solutions, test_generation = two_sum_fixtures

    buggy_cpp = """
    class Solution {
    public:
        vector<int> twoSum(vector<int>& nums, int target) {
            // Intentionally wrong: always returns bogus indices
            return {999, 999};
        }
    };
    """

    buggy_solutions = SolutionGenerationResult(
        problem_id=1,
        title="Two Sum",
        slug="two-sum",
        brute_force=valid_solutions.brute_force,
        optimized=AlgorithmSolution(
            approach_name="Buggy Implementation",
            explanation="Returns wrong answer",
            code=buggy_cpp,
            time_complexity="O(1)",
            space_complexity="O(1)",
        ),
    )

    workflow = create_leetforge_workflow(
        fetch_problem_fn=lambda pid: problem,
        generate_solutions_fn=lambda prob, **kw: buggy_solutions,
        generate_tests_fn=lambda prob, **kw: test_generation,
        max_repair_attempts=0,
    )

    final_state = workflow.invoke(create_initial_state(1, max_repair_attempts=0))

    # The workflow itself completed normally (no operational failure)
    assert final_state["status"] == "completed"
    assert final_state["error"] is None

    # The algorithmic failure was caught by evaluation
    eval_summary = final_state["evaluation"]
    assert eval_summary is not None
    assert eval_summary.official_cases_passed == 0
    assert eval_summary.overall_verdict == VerificationVerdict.OFFICIAL_EXAMPLE_FAILED
