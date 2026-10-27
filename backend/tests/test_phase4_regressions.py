"""Regression tests for Phase 4 integration debugging and verification.

Covers:
- Test A: LLM parameter forwarding (target_ai_cases never reaches ChatGoogleGenerativeAI)
- Test B: C++ parameter normalization across supported types and qualifiers
- Test C: Shared C++17 harness compilation for Two Sum using local g++
- Test D: Normalization, execution, and evaluation of all 3 official Two Sum examples
- Test E: Graceful degradation upon Gemini 503 service unavailability
"""

import shutil
from unittest.mock import MagicMock, patch

import pytest

from app.agents.test_generator import generate_test_cases, infer_harness_contract
from app.config import Settings
from app.execution.evaluator import evaluate_problem_solutions
from app.execution.harness import generate_harness_code
from app.execution.serializers import clean_cpp_type, parse_cpp_parameter_decl, split_cpp_params
from app.leetcode.schemas import ProblemExample, LeetCodeProblem
from app.llm.client import get_gemini_client
from app.models.evaluation import VerificationVerdict
from app.models.solution import AlgorithmSolution, SolutionGenerationResult
from app.models.test_case import ComparisonStrategy, HarnessContract, TestCase, TestGenerationResult


@pytest.fixture
def two_sum_problem() -> LeetCodeProblem:
    """Fixture providing a validated Two Sum LeetCode problem model."""
    return LeetCodeProblem(
        problem_id=1,
        title="Two Sum",
        slug="two-sum",
        difficulty="Easy",
        description_text="Given an array of integers nums and an integer target, return indices of the two numbers such that they add up to target.",
        description_html="<p>Given an array of integers nums...</p>",
        examples=[
            ProblemExample(
                example_number=1,
                input="nums = [2,7,11,15], target = 9",
                output="[0,1]",
                explanation="Because nums[0] + nums[1] == 9, we return [0, 1].",
            ),
            ProblemExample(
                example_number=2,
                input="nums = [3,2,4], target = 6",
                output="[1,2]",
            ),
            ProblemExample(
                example_number=3,
                input="nums = [3,3], target = 6",
                output="[0,1]",
            ),
        ],
        constraints=[
            "2 <= nums.length <= 10^4",
            "-10^9 <= nums[i] <= 10^9",
            "-10^9 <= target <= 10^9",
            "Only one valid answer exists.",
        ],
        cpp_starter_code="""class Solution {
public:
    vector<int> twoSum(vector<int>& nums, int target) {
        
    }
};""",
        topic_tags=["Array", "Hash Table"],
    )


# =========================================================================
# Test A -- Incorrect LLM Configuration
# =========================================================================

def test_regression_test_a_target_ai_cases_not_forwarded_to_llm_constructor() -> None:
    """Test A: Verify that application parameters such as target_ai_cases never reach ChatGoogleGenerativeAI."""
    with patch("app.llm.client.ChatGoogleGenerativeAI") as mock_chat_cls:
        settings = Settings(gemini_api_key="mock-key", _env_file=None)
        
        # Call get_gemini_client with application-level parameters
        get_gemini_client(
            settings=settings,
            target_ai_cases=10,
            count=10,
            problem=None,
            max_attempts=3,
        )

        mock_chat_cls.assert_called_once()
        _, kwargs = mock_chat_cls.call_args
        assert "target_ai_cases" not in kwargs
        assert "count" not in kwargs
        assert "problem" not in kwargs
        assert "max_attempts" not in kwargs


def test_regression_test_a_generate_test_cases_separates_application_params(
    two_sum_problem: LeetCodeProblem,
) -> None:
    """Test A: Verify generate_test_cases separates target_ai_cases from LLM kwargs."""
    with patch("app.agents.test_generator.get_gemini_client") as mock_get_client:
        mock_llm = MagicMock()
        mock_structured = MagicMock()
        mock_structured.invoke.return_value = MagicMock(test_cases=[], notes=[])
        mock_llm.with_structured_output.return_value = mock_structured
        mock_get_client.return_value = mock_llm

        settings = Settings(gemini_api_key="mock-key", _env_file=None)
        
        # Invoke generate_test_cases with target_ai_cases
        generate_test_cases(two_sum_problem, target_ai_cases=5, settings=settings)

        mock_get_client.assert_called_once()
        _, kwargs = mock_get_client.call_args
        assert "target_ai_cases" not in kwargs
        assert "count" not in kwargs


# =========================================================================
# Test B -- Parameter Normalization
# =========================================================================

def test_regression_test_b_parameter_normalization() -> None:
    """Test B: Verify normalization of parameter declarations into canonical types."""
    # 1. vector<int>& nums
    assert clean_cpp_type("vector<int>& nums") == "vector<int>"
    decl, name = parse_cpp_parameter_decl("vector<int>& nums")
    assert decl == "vector<int>&"
    assert name == "nums"

    # 2. int target
    assert clean_cpp_type("int target") == "int"
    decl, name = parse_cpp_parameter_decl("int target")
    assert decl == "int"
    assert name == "target"

    # 3. const vector<int>& nums
    assert clean_cpp_type("const vector<int>& nums") == "vector<int>"
    decl, name = parse_cpp_parameter_decl("const vector<int>& nums")
    assert decl == "const vector<int>&"
    assert name == "nums"

    # 4. string s
    assert clean_cpp_type("string s") == "string"
    decl, name = parse_cpp_parameter_decl("string s")
    assert decl == "string"
    assert name == "s"

    # 5. const string& s
    assert clean_cpp_type("const string& s") == "string"
    decl, name = parse_cpp_parameter_decl("const string& s")
    assert decl == "const string&"
    assert name == "s"

    # 6. vector<vector<int>>& matrix
    assert clean_cpp_type("vector<vector<int>>& matrix") == "vector<vector<int>>"
    decl, name = parse_cpp_parameter_decl("vector<vector<int>>& matrix")
    assert decl == "vector<vector<int>>&"
    assert name == "matrix"

    # 7. long long value
    assert clean_cpp_type("long long value") == "long long"
    decl, name = parse_cpp_parameter_decl("long long value")
    assert decl == "long long"
    assert name == "value"

    # 8. double x
    assert clean_cpp_type("double x") == "double"
    decl, name = parse_cpp_parameter_decl("double x")
    assert decl == "double"
    assert name == "x"

    # 9. bool flag
    assert clean_cpp_type("bool flag") == "bool"
    decl, name = parse_cpp_parameter_decl("bool flag")
    assert decl == "bool"
    assert name == "flag"

    # 10. Unsupported pointer types remain preserved as pointers
    assert clean_cpp_type("int* nums") == "int*"
    assert clean_cpp_type("ListNode* head") == "ListNode*"


def test_regression_test_b_infer_harness_contract_normalizes_starter(
    two_sum_problem: LeetCodeProblem,
) -> None:
    """Test B: Verify infer_harness_contract parses starter code into clean type signatures."""
    contract = infer_harness_contract(two_sum_problem)
    assert contract.method_name == "twoSum"
    assert contract.return_type == "vector<int>"
    assert contract.argument_types == ["vector<int>&", "int"]
    assert contract.is_supported_for_execution is True


# =========================================================================
# Test C -- Shared Harness Generation and Local Compilation
# =========================================================================

def test_regression_test_c_shared_harness_compiles_with_gpp(
    two_sum_problem: LeetCodeProblem,
    tmp_path,
) -> None:
    """Test C: Generate a deterministic harness for Two Sum and verify it compiles with g++."""
    if not shutil.which("g++"):
        pytest.skip("g++ not available in local environment.")

    from app.execution.compiler import compile_cpp_source

    contract = infer_harness_contract(two_sum_problem)
    solution_code = """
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

    harness_src = generate_harness_code(solution_code, contract)
    assert "class Solution" in harness_src
    assert "solver.twoSum(arg_0, arg_1)" in harness_src

    comp_res = compile_cpp_source(
        source_code=harness_src,
        output_dir=tmp_path,
        binary_name="test_c_twosum",
        timeout=30.0,
    )
    assert comp_res.success is True, f"Compilation failed: {comp_res.error_message}"
    assert comp_res.binary_path is not None


# =========================================================================
# Test D -- Official Examples Execution and Evaluation
# =========================================================================

def test_regression_test_d_official_examples_evaluated_and_passed(
    two_sum_problem: LeetCodeProblem,
) -> None:
    """Test D: Verify all 3 official Two Sum examples can be normalized, executed, and evaluated."""
    if not shutil.which("g++"):
        pytest.skip("g++ not available in local environment.")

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

    contract = infer_harness_contract(two_sum_problem)
    official_cases = [
        TestCase(
            id=f"official-{idx}",
            name=f"Official Example {idx}",
            category="official_example",
            input_data=ex.input,
            expected_output=ex.output,
            expected_output_status="official",
            source="official_example",
        )
        for idx, ex in enumerate(two_sum_problem.examples, 1)
    ]

    test_res = TestGenerationResult(
        problem_id=1,
        test_cases=official_cases,
        total_cases=len(official_cases),
        official_count=len(official_cases),
        ai_generated_count=0,
        harness_contract=contract,
    )

    summary = evaluate_problem_solutions(sol_res, test_res)
    assert summary.compilation_errors == 0
    assert summary.official_cases_evaluated == 3
    assert summary.official_cases_passed == 3
    assert summary.overall_verdict == VerificationVerdict.OFFICIAL_EXAMPLES_PASSED


# =========================================================================
# Test E -- AI Generation Failure (Gemini 503 Graceful Fallback)
# =========================================================================

def test_regression_test_e_ai_generation_503_graceful_fallback(
    two_sum_problem: LeetCodeProblem,
) -> None:
    """Test E: Mock repeated Gemini 503 errors and verify graceful degradation."""
    with patch("app.agents.test_generator.get_gemini_client") as mock_get_client:
        mock_llm = MagicMock()
        mock_structured = MagicMock()
        # Mock repeated 503 UNAVAILABLE exceptions
        mock_structured.invoke.side_effect = Exception("503 UNAVAILABLE: The service is temporarily overloaded.")
        mock_llm.with_structured_output.return_value = mock_structured
        mock_get_client.return_value = mock_llm

        settings = Settings(gemini_api_key="mock-key", _env_file=None)
        
        test_result = generate_test_cases(
            two_sum_problem,
            target_ai_cases=6,
            settings=settings,
            max_attempts=2,
        )

        # 1. Preserves official examples
        assert test_result.official_count == 3
        assert len(test_result.test_cases) == 3
        assert all(tc.source == "official_example" for tc in test_result.test_cases)

        # 2. Reports AI generation as unavailable with reason in notes
        assert test_result.ai_generated_count == 0
        assert any("AI Test Generation: UNAVAILABLE" in note for note in test_result.notes)
        assert any("Gemini 503" in note for note in test_result.notes)

        # 3. Does not fabricate test results
        assert test_result.ai_generated_count == 0
