"""Tests for LangChain solution generator using mocks."""

from unittest.mock import MagicMock, patch

import pytest

from app.agents.solution_generator import _LLMSolutionOutput, generate_solutions
from app.config import Settings
from app.leetcode.schemas import LeetCodeProblem, ProblemExample
from app.models.solution import AlgorithmSolution, SolutionGenerationResult


@pytest.fixture
def sample_problem() -> LeetCodeProblem:
    """Fixture providing a mock Two Sum LeetCode problem."""
    return LeetCodeProblem(
        problem_id=1,
        title="Two Sum",
        slug="two-sum",
        difficulty="Easy",
        description_text="Given an array of integers nums and an integer target, return indices...",
        constraints=["2 <= nums.length <= 10^4", "-10^9 <= nums[i] <= 10^9"],
        examples=[
            ProblemExample(input="nums = [2,7,11,15], target = 9", output="[0,1]", explanation="2+7=9")
        ],
        cpp_starter_code="class Solution {\npublic:\n    vector<int> twoSum(vector<int>& nums, int target) {\n        \n    }\n};",
    )


@pytest.fixture
def mock_solution_output() -> _LLMSolutionOutput:
    """Fixture providing valid generated solutions."""
    bf = AlgorithmSolution(
        approach_name="Brute Force Nested Loops",
        explanation="Iterate through every pair of elements and check their sum.",
        code="class Solution {\npublic:\n    vector<int> twoSum(vector<int>& nums, int target) {\n        for(int i=0; i<nums.size(); ++i)\n            for(int j=i+1; j<nums.size(); ++j)\n                if(nums[i]+nums[j]==target) return {i, j};\n        return {};\n    }\n};",
        time_complexity="O(n^2)",
        space_complexity="O(1)",
        key_data_structures=["vector"],
        edge_cases_handled=["Single pair input"],
    )
    opt = AlgorithmSolution(
        approach_name="One-Pass Hash Map",
        explanation="Store complements in an unordered_map for O(1) average lookup.",
        code="class Solution {\npublic:\n    vector<int> twoSum(vector<int>& nums, int target) {\n        unordered_map<int, int> seen;\n        for(int i=0; i<nums.size(); ++i) {\n            int comp = target - nums[i];\n            if(seen.count(comp)) return {seen[comp], i};\n            seen[nums[i]] = i;\n        }\n        return {};\n    }\n};",
        time_complexity="O(n)",
        space_complexity="O(n)",
        key_data_structures=["unordered_map", "vector"],
        edge_cases_handled=["Duplicates", "Negative values"],
    )
    return _LLMSolutionOutput(brute_force=bf, optimized=opt, notes=["Standard optimal hash map"])


def test_generate_solutions_success(sample_problem: LeetCodeProblem, mock_solution_output: _LLMSolutionOutput) -> None:
    """Verify generate_solutions returns structured SolutionGenerationResult."""
    with patch("app.agents.solution_generator.get_gemini_client") as mock_get_client:
        mock_client = MagicMock()
        mock_runnable = MagicMock()
        mock_runnable.invoke.return_value = mock_solution_output
        mock_client.with_structured_output.return_value = mock_runnable
        mock_get_client.return_value = mock_client

        settings = Settings(gemini_api_key="mock-key", _env_file=None)
        result: SolutionGenerationResult = generate_solutions(sample_problem, settings=settings)

        assert result.problem_id == 1
        assert result.title == "Two Sum"
        assert result.generation_status == "generated_unverified"
        assert result.brute_force.approach_name == "Brute Force Nested Loops"
        assert result.optimized.approach_name == "One-Pass Hash Map"
        assert result.brute_force.time_complexity == "O(n^2)"
        assert result.optimized.time_complexity == "O(n)"
        assert "class Solution" in result.brute_force.code
        assert "class Solution" in result.optimized.code


def test_generate_solutions_retries_on_transient_error(
    sample_problem: LeetCodeProblem, mock_solution_output: _LLMSolutionOutput
) -> None:
    """Verify generate_solutions retries when first attempt raises an exception."""
    with patch("app.agents.solution_generator.get_gemini_client") as mock_get_client:
        mock_client = MagicMock()
        mock_runnable = MagicMock()
        # Fail on attempt 1, succeed on attempt 2
        mock_runnable.invoke.side_effect = [Exception("Transient model error"), mock_solution_output]
        mock_client.with_structured_output.return_value = mock_runnable
        mock_get_client.return_value = mock_client

        settings = Settings(gemini_api_key="mock-key", _env_file=None)
        result = generate_solutions(sample_problem, settings=settings, max_attempts=2)

        assert result.problem_id == 1
        assert mock_runnable.invoke.call_count == 2


def test_generate_solutions_fails_after_max_attempts(sample_problem: LeetCodeProblem) -> None:
    """Verify generate_solutions raises ValueError when all attempts fail."""
    with patch("app.agents.solution_generator.get_gemini_client") as mock_get_client:
        mock_client = MagicMock()
        mock_runnable = MagicMock()
        mock_runnable.invoke.side_effect = Exception("Persistent schema error")
        mock_client.with_structured_output.return_value = mock_runnable
        mock_get_client.return_value = mock_client

        settings = Settings(gemini_api_key="mock-key", _env_file=None)
        with pytest.raises(ValueError, match="Solution generation failed after 2 attempts"):
            generate_solutions(sample_problem, settings=settings, max_attempts=2)


def test_generate_solutions_records_method_mismatch_warning(sample_problem: LeetCodeProblem) -> None:
    """Verify that a warning is recorded if the expected starter method is missing."""
    bf = AlgorithmSolution(
        approach_name="Baseline",
        explanation="...",
        code="class Solution { public: void differentMethodName() {} };",
        time_complexity="O(n)",
        space_complexity="O(1)",
    )
    opt = AlgorithmSolution(
        approach_name="Optimized",
        explanation="...",
        code="class Solution { public: void differentMethodName() {} };",
        time_complexity="O(n)",
        space_complexity="O(1)",
    )
    mismatched_output = _LLMSolutionOutput(brute_force=bf, optimized=opt)

    with patch("app.agents.solution_generator.get_gemini_client") as mock_get_client:
        mock_client = MagicMock()
        mock_runnable = MagicMock()
        mock_runnable.invoke.return_value = mismatched_output
        mock_client.with_structured_output.return_value = mock_runnable
        mock_get_client.return_value = mock_client

        settings = Settings(gemini_api_key="mock-key", _env_file=None)
        result = generate_solutions(sample_problem, settings=settings)

        assert any("twoSum" in note for note in result.notes)
