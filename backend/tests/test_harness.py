"""Unit tests for deterministic C++ test harness generation."""

import pytest

from app.execution.exceptions import UnsupportedTypeError
from app.execution.harness import generate_harness_code
from app.models.test_case import ComparisonStrategy, HarnessContract


def test_generate_harness_two_sum() -> None:
    """Verify harness code generation for Two Sum signature."""
    contract = HarnessContract(
        problem_id=1,
        method_name="twoSum",
        argument_types=["vector<int>&", "int"],
        return_type="vector<int>",
        comparison_strategy=ComparisonStrategy.ORDER_INSENSITIVE_ARRAY,
    )
    code = """class Solution {
    public:
        vector<int> twoSum(vector<int>& nums, int target) {
            return {0, 1};
        }
    };"""

    harness = generate_harness_code(code, contract)
    assert "class Solution" in harness
    assert "int main()" in harness
    assert "read_vector_int(std::cin)" in harness
    assert "read_int(std::cin)" in harness
    assert "solver.twoSum(arg_0, arg_1)" in harness
    assert "print_val(result)" in harness


def test_generate_harness_valid_parentheses() -> None:
    """Verify harness code generation for Valid Parentheses signature."""
    contract = HarnessContract(
        problem_id=20,
        method_name="isValid",
        argument_types=["string"],
        return_type="bool",
        comparison_strategy=ComparisonStrategy.EXACT_MATCH,
    )
    code = """class Solution {
    public:
        bool isValid(string s) {
            return true;
        }
    };"""

    harness = generate_harness_code(code, contract)
    assert "read_string(std::cin)" in harness
    assert "solver.isValid(arg_0)" in harness
    assert "print_val(result)" in harness


def test_generate_harness_in_place_void() -> None:
    """Verify harness code generation for in-place void modifying methods."""
    contract = HarnessContract(
        problem_id=283,
        method_name="moveZeroes",
        argument_types=["vector<int>&"],
        return_type="void",
        comparison_strategy=ComparisonStrategy.IN_PLACE_MODIFICATION,
    )
    code = """class Solution {
    public:
        void moveZeroes(vector<int>& nums) {}
    };"""

    harness = generate_harness_code(code, contract)
    assert "solver.moveZeroes(arg_0);" in harness
    assert "print_val(arg_0);" in harness


def test_generate_harness_rejects_unsupported_type() -> None:
    """Verify unsupported types or unsupported contract raises UnsupportedTypeError."""
    unsupported_contract = HarnessContract(
        problem_id=999,
        method_name="customApi",
        argument_types=["CustomClass*"],
        return_type="void",
        is_supported_for_execution=True,
    )
    code = "class Solution {};"

    with pytest.raises(UnsupportedTypeError):
        generate_harness_code(code, unsupported_contract)


def test_generate_harness_honors_unsupported_flag() -> None:
    """Verify contract explicitly flagged is_supported_for_execution=False raises UnsupportedTypeError."""
    contract = HarnessContract(
        problem_id=146,
        method_name="LRUCache",
        argument_types=["int"],
        return_type="int",
        is_supported_for_execution=False,
        unsupported_reason="Stateful design class problem.",
    )
    with pytest.raises(UnsupportedTypeError) as exc_info:
        generate_harness_code("class Solution {};", contract)
    assert "Stateful design class" in str(exc_info.value)
