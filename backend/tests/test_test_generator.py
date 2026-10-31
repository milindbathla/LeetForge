"""Tests for test case generation, provenance tracking, and harness contract inference."""

from unittest.mock import MagicMock, patch

import pytest

from app.agents.test_generator import (
    _AITestCaseItem,
    _LLMTestOutput,
    generate_test_cases,
    infer_harness_contract,
)
from app.config import Settings
from app.leetcode.schemas import LeetCodeProblem, ProblemExample
from app.models.test_case import ComparisonStrategy


@pytest.fixture
def two_sum_problem() -> LeetCodeProblem:
    """Fixture for Two Sum problem."""
    return LeetCodeProblem(
        problem_id=1,
        title="Two Sum",
        slug="two-sum",
        difficulty="Easy",
        description_text="Given an array of integers nums and an integer target, return indices. You can return the answer in any order.",
        constraints=["2 <= nums.length <= 10^4", "-10^9 <= nums[i] <= 10^9"],
        examples=[
            ProblemExample(input="nums = [2,7,11,15], target = 9", output="[0,1]", explanation="nums[0] + nums[1] == 9"),
            ProblemExample(input="nums = [3,2,4], target = 6", output="[1,2]"),
        ],
        cpp_starter_code="class Solution {\npublic:\n    vector<int> twoSum(vector<int>& nums, int target) {\n        \n    }\n};",
    )


def test_infer_harness_contract_order_insensitive_array(two_sum_problem: LeetCodeProblem) -> None:
    """Verify inference of order-insensitive array strategy when description allows any order."""
    contract = infer_harness_contract(two_sum_problem)

    assert contract.problem_id == 1
    assert contract.method_name == "twoSum"
    assert contract.return_type == "vector<int>"
    assert len(contract.argument_types) == 2
    assert contract.comparison_strategy == ComparisonStrategy.ORDER_INSENSITIVE_ARRAY
    assert contract.is_supported_for_execution is True


def test_infer_harness_contract_tree_node() -> None:
    """Verify inference of TREE_EQUALITY strategy for binary tree problems."""
    tree_prob = LeetCodeProblem(
        problem_id=94,
        title="Binary Tree Inorder Traversal",
        slug="binary-tree-inorder-traversal",
        difficulty="Easy",
        cpp_starter_code="class Solution {\npublic:\n    vector<int> inorderTraversal(TreeNode* root) {}\n};",
    )
    contract = infer_harness_contract(tree_prob)

    assert contract.method_name == "inorderTraversal"
    assert contract.comparison_strategy == ComparisonStrategy.TREE_EQUALITY


def test_infer_harness_contract_list_node() -> None:
    """Verify inference of LINKED_LIST_EQUALITY strategy for linked list problems."""
    list_prob = LeetCodeProblem(
        problem_id=206,
        title="Reverse Linked List",
        slug="reverse-linked-list",
        difficulty="Easy",
        cpp_starter_code="class Solution {\npublic:\n    ListNode* reverseList(ListNode* head) {}\n};",
    )
    contract = infer_harness_contract(list_prob)

    assert contract.method_name == "reverseList"
    assert contract.comparison_strategy == ComparisonStrategy.LINKED_LIST_EQUALITY


def test_infer_harness_contract_in_place_modification() -> None:
    """Verify inference of IN_PLACE_MODIFICATION for void functions with reference parameters."""
    void_prob = LeetCodeProblem(
        problem_id=283,
        title="Move Zeroes",
        slug="move-zeroes",
        difficulty="Easy",
        cpp_starter_code="class Solution {\npublic:\n    void moveZeroes(vector<int>& nums) {}\n};",
    )
    contract = infer_harness_contract(void_prob)

    assert contract.method_name == "moveZeroes"
    assert contract.return_type == "void"
    assert contract.comparison_strategy == ComparisonStrategy.IN_PLACE_MODIFICATION


def test_infer_harness_contract_unsupported_categories() -> None:
    """Verify that concurrency or design problems are marked unsupported for execution."""
    concurrency_prob = LeetCodeProblem(
        problem_id=1114,
        title="Print in Order",
        slug="print-in-order",
        difficulty="Easy",
        topic_tags=["Concurrency"],
        cpp_starter_code="class Foo { public: void first() {} };",
    )
    contract = infer_harness_contract(concurrency_prob)

    assert contract.is_supported_for_execution is False
    assert "deferred past MVP" in (contract.unsupported_reason or "")


def test_generate_test_cases_extracts_official_and_ai_cases(two_sum_problem: LeetCodeProblem) -> None:
    """Verify generate_test_cases preserves official examples and labels AI cases as unverified."""
    mock_ai_cases = _LLMTestOutput(
        test_cases=[
            _AITestCaseItem(
                name="Minimal 2-element array",
                category="boundary",
                input_data="nums = [3, 3], target = 6",
                expected_output="[0, 1]",
                explanation="Minimum permitted length constraint.",
            ),
            _AITestCaseItem(
                name="Negative elements",
                category="edge_case",
                input_data="nums = [-1, -2, -3, -4, -5], target = -8",
                expected_output="[2, 4]",
                explanation="All negative elements.",
            ),
        ]
    )

    with patch("app.agents.test_generator.get_gemini_client") as mock_get_client:
        mock_client = MagicMock()
        mock_runnable = MagicMock()
        mock_runnable.invoke.return_value = mock_ai_cases
        mock_client.with_structured_output.return_value = mock_runnable
        mock_get_client.return_value = mock_client

        settings = Settings(gemini_api_key="mock-key", _env_file=None)
        result = generate_test_cases(two_sum_problem, count=2, settings=settings)

        assert result.problem_id == 1
        assert result.official_count == 2
        assert result.ai_generated_count == 2
        assert result.total_cases == 4

        # Official cases must have official provenance
        official_case = result.test_cases[0]
        assert official_case.source == "official_example"
        assert official_case.expected_output_status == "official"

        # AI-generated cases MUST have unverified provenance
        ai_case = result.test_cases[2]
        assert ai_case.source == "ai_generated"
        assert ai_case.expected_output_status == "unverified"
        assert ai_case.category == "boundary"


def test_generate_test_cases_retries_on_llm_failure(two_sum_problem: LeetCodeProblem) -> None:
    """Verify test generator retries on transient LLM error and recovers."""
    mock_ai_cases = _LLMTestOutput(
        test_cases=[
            _AITestCaseItem(
                name="Single test",
                category="normal",
                input_data="nums = [1, 2], target = 3",
            )
        ]
    )

    with patch("app.agents.test_generator.get_gemini_client") as mock_get_client:
        mock_client = MagicMock()
        mock_runnable = MagicMock()
        # Fail on call 1, succeed on call 2
        mock_runnable.invoke.side_effect = [Exception("Temporary error"), mock_ai_cases]
        mock_client.with_structured_output.return_value = mock_runnable
        mock_get_client.return_value = mock_client

        settings = Settings(gemini_api_key="mock-key", _env_file=None)
        result = generate_test_cases(two_sum_problem, count=1, settings=settings, max_attempts=2)

        assert result.ai_generated_count == 1
        assert mock_runnable.invoke.call_count == 2


def test_generate_test_cases_zero_count_does_not_call_gemini(
    two_sum_problem: LeetCodeProblem,
) -> None:
    """Generated solutions can be returned without extra test-generation API calls."""
    with patch("app.agents.test_generator.get_gemini_client") as mock_get_client:
        result = generate_test_cases(
            two_sum_problem,
            count=0,
            settings=Settings(_env_file=None),
        )

    mock_get_client.assert_not_called()
    assert result.official_count == 2
    assert result.ai_generated_count == 0
    assert result.total_cases == 2
    assert result.harness_contract.problem_id == 1
    assert all(tc.source == "official_example" for tc in result.test_cases)
