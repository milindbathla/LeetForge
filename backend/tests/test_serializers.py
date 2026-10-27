"""Unit tests for input/output serialization and normalizers."""

import pytest

from app.execution.exceptions import InvalidInputError, SerializationError
from app.execution.serializers import (
    clean_cpp_type,
    normalize_expected_output,
    normalize_test_input,
    parse_cpp_parameter_decl,
    serialize_arg_to_line,
    split_cpp_params,
)


def test_clean_cpp_type() -> None:
    """Verify C++ type references and cv-qualifiers are stripped cleanly."""
    assert clean_cpp_type("vector<int>&") == "vector<int>"
    assert clean_cpp_type("const string&") == "string"
    assert clean_cpp_type("const vector<long long>&") == "vector<long long>"
    assert clean_cpp_type("int") == "int"
    assert clean_cpp_type("vector<vector<int>>&") == "vector<vector<int>>"
    # Full parameter declarations with parameter names
    assert clean_cpp_type("vector<int>& nums") == "vector<int>"
    assert clean_cpp_type("int target") == "int"
    assert clean_cpp_type("const vector<int>& nums") == "vector<int>"
    assert clean_cpp_type("string s") == "string"
    assert clean_cpp_type("const string& s") == "string"
    assert clean_cpp_type("vector<vector<int>>& matrix") == "vector<vector<int>>"
    assert clean_cpp_type("long long value") == "long long"
    assert clean_cpp_type("double x") == "double"
    assert clean_cpp_type("bool flag") == "bool"
    # Pointers remain preserved so they are detected as unsupported
    assert clean_cpp_type("int* arr") == "int*"
    assert clean_cpp_type("ListNode* head") == "ListNode*"


def test_parse_cpp_parameter_decl() -> None:
    """Verify separation of C++ parameter declarations into type and parameter name."""
    assert parse_cpp_parameter_decl("vector<int>& nums") == ("vector<int>&", "nums")
    assert parse_cpp_parameter_decl("const vector<int>& nums") == ("const vector<int>&", "nums")
    assert parse_cpp_parameter_decl("int target") == ("int", "target")
    assert parse_cpp_parameter_decl("string s") == ("string", "s")
    assert parse_cpp_parameter_decl("const string& s") == ("const string&", "s")
    assert parse_cpp_parameter_decl("vector<vector<int>>& matrix") == ("vector<vector<int>>&", "matrix")
    assert parse_cpp_parameter_decl("long long value") == ("long long", "value")
    assert parse_cpp_parameter_decl("double x") == ("double", "x")
    assert parse_cpp_parameter_decl("bool flag") == ("bool", "flag")
    assert parse_cpp_parameter_decl("vector<int>&") == ("vector<int>&", None)
    assert parse_cpp_parameter_decl("int") == ("int", None)


def test_split_cpp_params() -> None:
    """Verify splitting parameter lists on commas outside template brackets."""
    assert split_cpp_params("vector<int>& nums, int target") == ["vector<int>& nums", "int target"]
    assert split_cpp_params("unordered_map<int, vector<int>>& g, int s") == [
        "unordered_map<int, vector<int>>& g",
        "int s",
    ]
    assert split_cpp_params("vector<vector<int>>& matrix") == ["vector<vector<int>>& matrix"]
    assert split_cpp_params("") == []


def test_normalize_test_input_json_array() -> None:
    """Verify JSON array strings are parsed directly into argument lists."""
    res = normalize_test_input("[[2, 7, 11, 15], 9]", expected_arg_count=2)
    assert res == [[2, 7, 11, 15], 9]


def test_normalize_test_input_json_dict_arguments() -> None:
    """Verify JSON objects with 'arguments' key are parsed."""
    res = normalize_test_input('{"arguments": [[3, 2, 4], 6]}', expected_arg_count=2)
    assert res == [[3, 2, 4], 6]


def test_normalize_test_input_leetcode_assignments() -> None:
    """Verify LeetCode variable assignment syntax is parsed into ordered argument list."""
    res = normalize_test_input("nums = [2,7,11,15], target = 9", expected_arg_count=2)
    assert res == [[2, 7, 11, 15], 9]

    # Multiple assignments with mixed types
    res2 = normalize_test_input('s = "()[]{}", k = 3', expected_arg_count=2)
    assert res2 == ["()[]{}", 3]


def test_normalize_test_input_single_string() -> None:
    """Verify single string parameter without variable assignment."""
    res = normalize_test_input('"()[]{}"', expected_arg_count=1)
    assert res == ["()[]{}"]

    res_raw = normalize_test_input("()[]{}", expected_arg_count=1)
    assert res_raw == ["()[]{}"]


def test_normalize_test_input_rejects_empty_and_mismatch() -> None:
    """Verify invalid or mismatched argument counts raise InvalidInputError."""
    with pytest.raises(InvalidInputError):
        normalize_test_input("", expected_arg_count=1)

    with pytest.raises(InvalidInputError):
        normalize_test_input("nums = [1, 2]", expected_arg_count=2)


def test_normalize_expected_output() -> None:
    """Verify expected output strings are parsed into Python primitives and arrays."""
    assert normalize_expected_output("[0, 1]") == [0, 1]
    assert normalize_expected_output("true") is True
    assert normalize_expected_output("false") is False
    assert normalize_expected_output("42") == 42
    assert normalize_expected_output('"hello"') == "hello"
    assert normalize_expected_output("hello") == "hello"
    assert normalize_expected_output(None) is None


def test_serialize_arg_to_line_types() -> None:
    """Verify serializing various Python types into C++ harness input lines."""
    assert serialize_arg_to_line(42, "int") == "42"
    assert serialize_arg_to_line(1234567890123, "long long") == "1234567890123"
    assert serialize_arg_to_line(True, "bool") == "true"
    assert serialize_arg_to_line(False, "bool") == "false"
    assert serialize_arg_to_line(3.14, "double") == "3.14"
    assert serialize_arg_to_line("hello", "string") == '"hello"'
    assert serialize_arg_to_line([2, 7, 11], "vector<int>&") == "[2, 7, 11]"
    assert serialize_arg_to_line(["a", "b"], "vector<string>") == '["a", "b"]'
    assert serialize_arg_to_line([[1, 2], [3, 4]], "vector<vector<int>>") == "[[1, 2], [3, 4]]"


def test_serialize_arg_to_line_type_mismatch_raises() -> None:
    """Verify invalid types for requested C++ signature raise SerializationError."""
    with pytest.raises(SerializationError):
        serialize_arg_to_line("not_an_int", "int")

    with pytest.raises(SerializationError):
        serialize_arg_to_line("not_a_vector", "vector<int>")
