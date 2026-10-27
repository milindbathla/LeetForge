"""Deterministic C++17 test harness generator for LeetCode solution candidates."""

from app.execution.exceptions import UnsupportedTypeError
from app.execution.serializers import clean_cpp_type
from app.models.test_case import HarnessContract

# Supported C++ types for deterministic harness code generation
SUPPORTED_ARG_TYPES = {
    "int",
    "long long",
    "bool",
    "double",
    "string",
    "vector<int>",
    "vector<long long>",
    "vector<string>",
    "vector<vector<int>>",
}

SUPPORTED_RETURN_TYPES = SUPPORTED_ARG_TYPES.union({"void"})


_CPP_HARNESS_PREAMBLE = """#include <iostream>
#include <vector>
#include <string>
#include <sstream>
#include <algorithm>
#include <cstdint>
#include <iomanip>
#include <cctype>
#include <unordered_map>
#include <unordered_set>
#include <map>
#include <set>
#include <queue>
#include <stack>
#include <deque>
#include <utility>
#include <cmath>
#include <functional>

using namespace std;

#ifndef LEETCODE_STRUCTS
#define LEETCODE_STRUCTS
struct ListNode {
    int val;
    ListNode *next;
    ListNode() : val(0), next(nullptr) {}
    ListNode(int x) : val(x), next(nullptr) {}
    ListNode(int x, ListNode *next) : val(x), next(next) {}
};
struct TreeNode {
    int val;
    TreeNode *left;
    TreeNode *right;
    TreeNode() : val(0), left(nullptr), right(nullptr) {}
    TreeNode(int x) : val(x), left(nullptr), right(nullptr) {}
    TreeNode(int x, TreeNode *left, TreeNode *right) : val(x), left(left), right(right) {}
};
#endif

// --- Helper JSON Deserializers ---
static void skip_ws(std::istream& is) {
    while (is && std::isspace(is.peek())) {
        is.get();
    }
}

static int read_int(std::istream& is) {
    skip_ws(is);
    int val = 0;
    is >> val;
    return val;
}

static long long read_long_long(std::istream& is) {
    skip_ws(is);
    long long val = 0;
    is >> val;
    return val;
}

static double read_double(std::istream& is) {
    skip_ws(is);
    double val = 0.0;
    is >> val;
    return val;
}

static bool read_bool(std::istream& is) {
    skip_ws(is);
    std::string s;
    while (is && !std::isspace(is.peek()) && is.peek() != ',' && is.peek() != ']') {
        s.push_back((char)is.get());
    }
    if (s == "true" || s == "1" || s == "True") return true;
    return false;
}

static std::string read_string(std::istream& is) {
    skip_ws(is);
    std::string res;
    if (is.peek() == '"') {
        is.get(); // consume opening quote
        while (is) {
            char c = (char)is.get();
            if (c == '"') break;
            if (c == '\\\\' && is) {
                char esc = (char)is.get();
                if (esc == 'n') res.push_back('\\n');
                else if (esc == 't') res.push_back('\\t');
                else if (esc == '"') res.push_back('"');
                else if (esc == '\\\\') res.push_back('\\\\');
                else res.push_back(esc);
            } else {
                res.push_back(c);
            }
        }
    } else {
        // Read unquoted token/line
        while (is && !std::isspace(is.peek()) && is.peek() != ',') {
            res.push_back((char)is.get());
        }
    }
    return res;
}

static std::vector<int> read_vector_int(std::istream& is) {
    skip_ws(is);
    std::vector<int> res;
    if (is.peek() == '[') {
        is.get(); // consume '['
        skip_ws(is);
        if (is.peek() == ']') {
            is.get();
            return res;
        }
        while (is) {
            skip_ws(is);
            if (is.peek() == ']') {
                is.get();
                break;
            }
            int x = read_int(is);
            res.push_back(x);
            skip_ws(is);
            if (is.peek() == ',') is.get();
        }
    }
    return res;
}

static std::vector<long long> read_vector_long_long(std::istream& is) {
    skip_ws(is);
    std::vector<long long> res;
    if (is.peek() == '[') {
        is.get();
        skip_ws(is);
        if (is.peek() == ']') {
            is.get();
            return res;
        }
        while (is) {
            skip_ws(is);
            if (is.peek() == ']') {
                is.get();
                break;
            }
            long long x = read_long_long(is);
            res.push_back(x);
            skip_ws(is);
            if (is.peek() == ',') is.get();
        }
    }
    return res;
}

static std::vector<std::string> read_vector_string(std::istream& is) {
    skip_ws(is);
    std::vector<std::string> res;
    if (is.peek() == '[') {
        is.get();
        skip_ws(is);
        if (is.peek() == ']') {
            is.get();
            return res;
        }
        while (is) {
            skip_ws(is);
            if (is.peek() == ']') {
                is.get();
                break;
            }
            std::string s = read_string(is);
            res.push_back(s);
            skip_ws(is);
            if (is.peek() == ',') is.get();
        }
    }
    return res;
}

static std::vector<std::vector<int>> read_vector_vector_int(std::istream& is) {
    skip_ws(is);
    std::vector<std::vector<int>> res;
    if (is.peek() == '[') {
        is.get();
        skip_ws(is);
        if (is.peek() == ']') {
            is.get();
            return res;
        }
        while (is) {
            skip_ws(is);
            if (is.peek() == ']') {
                is.get();
                break;
            }
            res.push_back(read_vector_int(is));
            skip_ws(is);
            if (is.peek() == ',') is.get();
        }
    }
    return res;
}

// --- Helper JSON Serializers ---
static void print_val(int v) { std::cout << v; }
static void print_val(long long v) { std::cout << v; }
static void print_val(double v) { std::cout << std::setprecision(10) << v; }
static void print_val(bool v) { std::cout << (v ? "true" : "false"); }

static void print_val(const std::string& s) {
    std::cout << '"';
    for (char c : s) {
        if (c == '"') std::cout << "\\\\\\"";
        else if (c == '\\\\') std::cout << "\\\\\\\\";
        else if (c == '\\n') std::cout << "\\\\n";
        else if (c == '\\t') std::cout << "\\\\t";
        else std::cout << c;
    }
    std::cout << '"';
}

template <typename T>
static void print_val(const std::vector<T>& vec) {
    std::cout << '[';
    for (size_t i = 0; i < vec.size(); ++i) {
        if (i > 0) std::cout << ", ";
        print_val(vec[i]);
    }
    std::cout << ']';
}
"""


def _get_reader_call_for_type(clean_type: str) -> str:
    """Return the C++ reader function call for a cleaned type."""
    mapping = {
        "int": "read_int(std::cin)",
        "long long": "read_long_long(std::cin)",
        "bool": "read_bool(std::cin)",
        "double": "read_double(std::cin)",
        "string": "read_string(std::cin)",
        "vector<int>": "read_vector_int(std::cin)",
        "vector<long long>": "read_vector_long_long(std::cin)",
        "vector<string>": "read_vector_string(std::cin)",
        "vector<vector<int>>": "read_vector_vector_int(std::cin)",
    }
    if clean_type not in mapping:
        raise UnsupportedTypeError(f"C++ type '{clean_type}' is not supported by the Phase 4 execution harness.")
    return mapping[clean_type]


def generate_harness_code(candidate_code: str, contract: HarnessContract) -> str:
    """Generate complete, compilable C++17 source embedding the solution candidate and test harness.

    Args:
        candidate_code: C++ source defining class Solution.
        contract: Shared execution contract specifying target method and argument types.

    Returns:
        str: Compilable C++17 source code.

    Raises:
        UnsupportedTypeError: If problem signature or types are outside the supported MVP subset.
    """
    if not contract.is_supported_for_execution:
        raise UnsupportedTypeError(
            contract.unsupported_reason or f"Problem #{contract.problem_id} is marked unsupported for execution."
        )

    clean_ret = clean_cpp_type(contract.return_type)
    if clean_ret not in SUPPORTED_RETURN_TYPES:
        raise UnsupportedTypeError(f"Return type '{contract.return_type}' is outside the supported execution subset.")

    clean_args: list[str] = []
    for arg_type in contract.argument_types:
        cleaned = clean_cpp_type(arg_type)
        if cleaned not in SUPPORTED_ARG_TYPES:
            raise UnsupportedTypeError(f"Argument type '{arg_type}' is outside the supported execution subset.")
        clean_args.append(cleaned)

    # Build argument declaration and reading lines in main()
    arg_decls: list[str] = []
    arg_names: list[str] = []
    for i, c_type in enumerate(clean_args):
        var_name = f"arg_{i}"
        arg_names.append(var_name)
        reader = _get_reader_call_for_type(c_type)
        arg_decls.append(f"    {c_type} {var_name} = {reader};")

    args_str = ", ".join(arg_names)
    read_block = "\n".join(arg_decls)

    if clean_ret == "void":
        # In-place modification: call method, then serialize the first argument
        if not arg_names:
            call_and_print = f"    solver.{contract.method_name}();\n    std::cout << \"null\\n\";"
        else:
            call_and_print = (
                f"    solver.{contract.method_name}({args_str});\n"
                f"    print_val({arg_names[0]});\n"
                f"    std::cout << \"\\n\";"
            )
    else:
        call_and_print = (
            f"    auto result = solver.{contract.method_name}({args_str});\n"
            f"    print_val(result);\n"
            f"    std::cout << \"\\n\";"
        )

    main_func = f"""int main() {{
    std::ios_base::sync_with_stdio(false);
    std::cin.tie(NULL);

    Solution solver;
{read_block}
{call_and_print}
    return 0;
}}
"""

    return f"{_CPP_HARNESS_PREAMBLE}\n// --- CANDIDATE SOLUTION ---\n{candidate_code}\n// --- END CANDIDATE SOLUTION ---\n\n{main_func}"
