"""Serializers and input/output normalizers for C++ test execution."""

import json
import re
from typing import Any

from app.execution.exceptions import InvalidInputError, SerializationError


def split_cpp_params(params_str: str) -> list[str]:
    """Split a C++ parameter list string on commas outside angle brackets.

    Examples:
        'vector<int>& nums, int target' -> ['vector<int>& nums', 'int target']
        'unordered_map<int, vector<int>>& g, int s' -> ['unordered_map<int, vector<int>>& g', 'int s']
    """
    params: list[str] = []
    current: list[str] = []
    depth = 0
    for char in params_str:
        if char == "<":
            depth += 1
            current.append(char)
        elif char == ">":
            depth = max(0, depth - 1)
            current.append(char)
        elif char == "," and depth == 0:
            p = "".join(current).strip()
            if p:
                params.append(p)
            current = []
        else:
            current.append(char)
    last = "".join(current).strip()
    if last:
        params.append(last)
    return params


def parse_cpp_parameter_decl(param_decl: str) -> tuple[str, str | None]:
    """Separate a C++ parameter declaration into (type_declaration, parameter_name).

    Examples:
        'vector<int>& nums' -> ('vector<int>&', 'nums')
        'const vector<int>& nums' -> ('const vector<int>&', 'nums')
        'int target' -> ('int', 'target')
        'string s' -> ('string', 's')
        'const string& s' -> ('const string&', 's')
        'vector<vector<int>>& matrix' -> ('vector<vector<int>>&', 'matrix')
        'long long value' -> ('long long', 'value')
        'double x' -> ('double', 'x')
        'bool flag' -> ('bool', 'flag')
        'vector<int>&' -> ('vector<int>&', None)
        'int' -> ('int', None)
        'long long' -> ('long long', None)
    """
    raw = param_decl.strip()
    if not raw:
        return ("", None)

    # 1. Handle template types: e.g. "vector<int>& nums", "const vector<vector<int>>& matrix"
    last_gt = raw.rfind(">")
    if last_gt != -1:
        type_prefix = raw[: last_gt + 1].strip()
        trailing = raw[last_gt + 1 :].strip()
        # trailing might be: '& nums', '&', 'nums', '* ptr', or empty
        match = re.match(r"^([&*]*)\s*([a-zA-Z_][a-zA-Z0-9_]*)?$", trailing)
        if match:
            qualifiers = match.group(1) or ""
            param_name = match.group(2) or None
            type_decl = f"{type_prefix}{qualifiers}".strip()
            return (type_decl, param_name)
        return (raw, None)

    # 2. Handle non-template types: e.g. "int target", "const string& s", "long long value"
    cpp_type_keywords = {
        "int",
        "long",
        "double",
        "float",
        "bool",
        "char",
        "void",
        "string",
        "const",
        "volatile",
        "unsigned",
        "signed",
        "ListNode",
        "TreeNode",
    }

    # Match trailing identifier preceded by optional &/* or whitespace
    match = re.search(r"\b([a-zA-Z_][a-zA-Z0-9_]*)\s*$", raw)
    if match:
        possible_name = match.group(1)
        if possible_name not in cpp_type_keywords:
            param_name = possible_name
            type_decl = raw[: match.start()].strip()
            type_decl = re.sub(r"\s+([&*])", r"\1", type_decl)
            return (type_decl, param_name)

    return (raw, None)


def clean_cpp_type(type_str: str) -> str:
    """Normalize a C++ parameter or return type string into its canonical base type.

    Strips parameter identifiers, cv-qualifiers, and reference qualifiers (&).
    Pointer marks (*) are preserved so unsupported pointer types remain explicitly unsupported.

    Examples:
        'vector<int>& nums' -> 'vector<int>'
        'const vector<int>& nums' -> 'vector<int>'
        'int target' -> 'int'
        'const string& s' -> 'string'
        'vector<vector<int>>& matrix' -> 'vector<vector<int>>'
        'long long value' -> 'long long'
        'double x' -> 'double'
        'bool flag' -> 'bool'
        'vector<int>&' -> 'vector<int>'
        'int' -> 'int'
    """
    type_decl, _ = parse_cpp_parameter_decl(type_str)
    cleaned = type_decl.strip()
    cleaned = re.sub(r"\bconst\b", "", cleaned)
    cleaned = re.sub(r"\bvolatile\b", "", cleaned)
    cleaned = re.sub(r"&", "", cleaned)
    # Collapse multiple whitespaces and remove space inside templates
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    cleaned = cleaned.replace("< ", "<").replace(" >", ">")
    return cleaned



def normalize_test_input(input_data: str, expected_arg_count: int | None = None) -> list[Any]:
    """Parse a test input string into a canonical list of Python argument objects without eval.

    Supports:
        - JSON arrays: '[[2, 7, 11, 15], 9]' -> [[2, 7, 11, 15], 9]
        - JSON dict with arguments key: '{"arguments": [[2, 7, 11, 15], 9]}'
        - LeetCode assignment sequences: 'nums = [2,7,11,15], target = 9'
        - Single primitives: '\"()[]{}\"' -> [\"()[]{}\"]

    Args:
        input_data: Raw input string from test case.
        expected_arg_count: Optional expected number of arguments for verification.

    Returns:
        list[Any]: Ordered list of parsed argument values.

    Raises:
        InvalidInputError: If the input cannot be safely parsed into arguments.
    """
    raw = input_data.strip()
    if not raw:
        if expected_arg_count == 0:
            return []
        raise InvalidInputError("Input data string is empty.")

    # 1. Attempt direct JSON parse
    try:
        parsed_json = json.loads(raw)
        if isinstance(parsed_json, dict) and "arguments" in parsed_json:
            args = parsed_json["arguments"]
            if isinstance(args, list):
                if expected_arg_count is not None and len(args) != expected_arg_count:
                    raise InvalidInputError(
                        f"Expected {expected_arg_count} arguments, but got {len(args)} in JSON."
                    )
                return args

        if isinstance(parsed_json, list):
            # If the method expects multiple arguments and the JSON list matches the count
            if expected_arg_count is not None and len(parsed_json) == expected_arg_count:
                return parsed_json
            # If the method expects exactly 1 argument and that argument is a list
            if expected_arg_count == 1:
                return [parsed_json]
            # If expected_arg_count is not specified, return the list
            if expected_arg_count is None:
                return parsed_json

        # If it's a single primitive (e.g. string, int, bool)
        if expected_arg_count == 1 or expected_arg_count is None:
            return [parsed_json]

    except json.JSONDecodeError:
        pass

    # 2. Parse LeetCode assignment format: "var1 = val1, var2 = val2, ..."
    # Detect variable assignment positions
    var_pattern = re.compile(r"([a-zA-Z_][a-zA-Z0-9_]*)\s*=")
    matches = list(var_pattern.finditer(raw))

    if matches:
        extracted_args: list[Any] = []
        for i, match in enumerate(matches):
            val_start = match.end()
            val_end = matches[i + 1].start() if i + 1 < len(matches) else len(raw)
            val_str = raw[val_start:val_end].strip()

            # Strip trailing comma separating arguments if present
            if val_str.endswith(","):
                val_str = val_str[:-1].strip()

            try:
                val = json.loads(val_str)
                extracted_args.append(val)
            except json.JSONDecodeError:
                # Handle unquoted strings or booleans
                if val_str.lower() == "true":
                    extracted_args.append(True)
                elif val_str.lower() == "false":
                    extracted_args.append(False)
                elif val_str.lower() == "null":
                    extracted_args.append(None)
                else:
                    # Treat as unquoted string literal
                    extracted_args.append(val_str)

        if expected_arg_count is not None and len(extracted_args) != expected_arg_count:
            raise InvalidInputError(
                f"Expected {expected_arg_count} arguments from assignments, parsed {len(extracted_args)}."
            )
        return extracted_args

    # 3. Handle single string literal without outer quotes (e.g. Valid Parentheses '()[]{}')
    if expected_arg_count == 1:
        return [raw]

    raise InvalidInputError(f"Could not parse test input safely into canonical arguments: '{raw[:60]}...'")


def normalize_expected_output(expected_output: Any) -> Any:
    """Normalize expected output into a canonical Python primitive or collection."""
    if expected_output is None:
        return None

    if not isinstance(expected_output, str):
        return expected_output

    trimmed = expected_output.strip()
    if not trimmed:
        return None

    try:
        return json.loads(trimmed)
    except json.JSONDecodeError:
        if trimmed.lower() == "true":
            return True
        if trimmed.lower() == "false":
            return False
        if trimmed.lower() == "null":
            return None
        return trimmed


def serialize_arg_to_line(arg_val: Any, cpp_type: str) -> str:
    """Serialize a single Python argument value into a JSON-compatible line for the C++ harness.

    Args:
        arg_val: The Python value (int, float, bool, str, list).
        cpp_type: The target C++ type string.

    Returns:
        str: Single line JSON representation.
    """
    clean_type = clean_cpp_type(cpp_type)

    if clean_type in ("int", "long long"):
        if not isinstance(arg_val, (int, float)) or isinstance(arg_val, bool):
            raise SerializationError(f"Expected integer for C++ type '{clean_type}', got {type(arg_val).__name__}")
        return str(int(arg_val))

    if clean_type == "double":
        if not isinstance(arg_val, (int, float)) or isinstance(arg_val, bool):
            raise SerializationError(f"Expected number for C++ type 'double', got {type(arg_val).__name__}")
        return str(float(arg_val))

    if clean_type == "bool":
        if not isinstance(arg_val, bool):
            if isinstance(arg_val, (int, str)):
                return "true" if str(arg_val).lower() in ("true", "1") else "false"
            raise SerializationError(f"Expected boolean for C++ type 'bool', got {type(arg_val).__name__}")
        return "true" if arg_val else "false"

    if clean_type == "string":
        val_str = str(arg_val) if arg_val is not None else ""
        return json.dumps(val_str)

    if clean_type in ("vector<int>", "vector<long long>"):
        if not isinstance(arg_val, (list, tuple)):
            raise SerializationError(f"Expected list for C++ type '{clean_type}', got {type(arg_val).__name__}")
        return json.dumps([int(x) for x in arg_val])

    if clean_type == "vector<string>":
        if not isinstance(arg_val, (list, tuple)):
            raise SerializationError(f"Expected list for C++ type '{clean_type}', got {type(arg_val).__name__}")
        return json.dumps([str(x) for x in arg_val])

    if clean_type == "vector<vector<int>>":
        if not isinstance(arg_val, (list, tuple)):
            raise SerializationError(f"Expected list of lists for C++ type '{clean_type}', got {type(arg_val).__name__}")
        return json.dumps([[int(x) for x in sub] for sub in arg_val])

    # Fallback to standard json dump
    return json.dumps(arg_val)
