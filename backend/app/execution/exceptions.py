"""Custom exceptions for C++ compilation, test harness execution, and evaluation."""


class ExecutionError(Exception):
    """Base exception for all C++ execution and evaluation errors."""


class CompilerNotFoundError(ExecutionError):
    """Raised when no compatible C++ compiler (e.g., g++) can be located."""


class CompilationError(ExecutionError):
    """Raised when compilation of C++ source fails with non-zero exit status."""

    def __init__(self, message: str, stderr: str = "", stdout: str = "", returncode: int = 1) -> None:
        super().__init__(message)
        self.stderr = stderr
        self.stdout = stdout
        self.returncode = returncode


class CompilationTimeoutError(ExecutionError):
    """Raised when C++ compilation exceeds configured timeout limits."""

    def __init__(self, message: str = "C++ compilation timed out.", timeout_seconds: float = 30.0) -> None:
        super().__init__(message)
        self.timeout_seconds = timeout_seconds


class RunnerTimeoutError(ExecutionError):
    """Raised when executing a compiled C++ binary exceeds time limits."""

    def __init__(self, message: str = "Execution timed out.", timeout_seconds: float = 2.0) -> None:
        super().__init__(message)
        self.timeout_seconds = timeout_seconds


class RunnerRuntimeError(ExecutionError):
    """Raised when a compiled C++ binary terminates with a non-zero exit code."""

    def __init__(self, message: str, returncode: int, stderr: str = "") -> None:
        super().__init__(message)
        self.returncode = returncode
        self.stderr = stderr


class OutputLimitExceededError(ExecutionError):
    """Raised when the process outputs more bytes than allowed."""


class InvalidInputError(ExecutionError):
    """Raised when test input data cannot be parsed into canonical arguments."""


class UnsupportedTypeError(ExecutionError):
    """Raised when a C++ type or problem category is not supported for execution."""


class SerializationError(ExecutionError):
    """Raised when output from C++ execution cannot be deserialized as JSON."""


class ComparisonError(ExecutionError):
    """Raised when two outputs cannot be compared under the selected comparison strategy."""
