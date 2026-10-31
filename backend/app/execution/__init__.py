"""C++ execution engine, deterministic test harnesses, and differential evaluation package."""

from app.execution.comparator import compare_outputs
from app.execution.compiler import compile_cpp_source, get_default_compiler
from app.execution.evaluator import evaluate_problem_solutions
from app.execution.judge0 import (
    Judge0Client,
    Judge0Error,
    Judge0RateLimitError,
    Judge0UnavailableError,
    evaluate_with_judge0,
)
from app.execution.exceptions import (
    CompilationError,
    CompilationTimeoutError,
    CompilerNotFoundError,
    ExecutionError,
    InvalidInputError,
    OutputLimitExceededError,
    RunnerRuntimeError,
    RunnerTimeoutError,
    SerializationError,
    UnsupportedTypeError,
)
from app.execution.harness import generate_harness_code
from app.execution.runner import execute_binary
from app.execution.serializers import (
    clean_cpp_type,
    normalize_expected_output,
    normalize_test_input,
    serialize_arg_to_line,
)

__all__ = [
    "compile_cpp_source",
    "get_default_compiler",
    "execute_binary",
    "generate_harness_code",
    "compare_outputs",
    "evaluate_problem_solutions",
    "clean_cpp_type",
    "normalize_test_input",
    "normalize_expected_output",
    "serialize_arg_to_line",
    "ExecutionError",
    "CompilerNotFoundError",
    "CompilationError",
    "CompilationTimeoutError",
    "RunnerTimeoutError",
    "RunnerRuntimeError",
    "OutputLimitExceededError",
    "InvalidInputError",
    "UnsupportedTypeError",
    "SerializationError",
]
