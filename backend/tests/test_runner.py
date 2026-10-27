"""Unit tests for the C++ execution runner."""

import subprocess
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

from app.execution.compiler import compile_cpp_source
from app.execution.runner import execute_binary
from app.models.execution import ExecutionStatus


def test_execute_binary_missing_file() -> None:
    """Verify executing a non-existent binary returns an execution error."""
    result = execute_binary("non_existent_binary_12345.exe", test_case_id="tc-1")
    assert result.status == ExecutionStatus.RUNTIME_ERROR
    assert result.return_code == -1
    assert "not found" in (result.error_message or "")


def test_execute_binary_success_and_json_parsing() -> None:
    """Verify executing a real compiled binary returns stdout and parsed JSON."""
    src = """
    #include <iostream>
    #include <string>
    int main() {
        std::string s;
        std::cin >> s;
        std::cout << "[0, 1]\\n";
        return 0;
    }
    """
    with tempfile.TemporaryDirectory(prefix="test_run_success_") as tmp_dir:
        comp = compile_cpp_source(src, tmp_dir, binary_name="run_ok")
        assert comp.success is True and comp.binary_path is not None

        result = execute_binary(comp.binary_path, input_text="hello", test_case_id="tc-2")
        assert result.status == ExecutionStatus.SUCCESS
        assert result.return_code == 0
        assert result.parsed_output == [0, 1]
        assert result.execution_time_ms > 0


def test_execute_binary_runtime_error() -> None:
    """Verify non-zero exit code is recorded as a runtime error."""
    src = """
    #include <cstdlib>
    int main() {
        return 42;
    }
    """
    with tempfile.TemporaryDirectory(prefix="test_run_err_") as tmp_dir:
        comp = compile_cpp_source(src, tmp_dir, binary_name="run_err")
        assert comp.success is True and comp.binary_path is not None

        result = execute_binary(comp.binary_path, test_case_id="tc-err")
        assert result.status == ExecutionStatus.RUNTIME_ERROR
        assert result.return_code == 42
        assert "exited with non-zero status" in (result.error_message or "")


def test_execute_binary_timeout() -> None:
    """Verify execution timeout is detected and flagged."""
    with patch("subprocess.run", side_effect=subprocess.TimeoutExpired(cmd=["test.exe"], timeout=0.5)):
        # Point to a dummy existing file
        with tempfile.NamedTemporaryFile(suffix=".exe") as tmp_file:
            result = execute_binary(tmp_file.name, timeout=0.5, test_case_id="tc-timeout")
            assert result.status == ExecutionStatus.TIMEOUT
            assert result.timed_out is True
            assert result.return_code == -1
            assert "timed out after 0.5 seconds" in (result.error_message or "")


def test_execute_binary_output_limit_exceeded() -> None:
    """Verify exceeding max_output_bytes returns output_limit_exceeded status."""
    fake_proc = MagicMock()
    fake_proc.stdout = "A" * 1000
    fake_proc.stderr = ""
    fake_proc.returncode = 0

    with patch("subprocess.run", return_value=fake_proc):
        with tempfile.NamedTemporaryFile(suffix=".exe") as tmp_file:
            result = execute_binary(tmp_file.name, max_output_bytes=500, test_case_id="tc-limit")
            assert result.status == ExecutionStatus.OUTPUT_LIMIT_EXCEEDED
            assert "exceeded limit" in (result.error_message or "")
            assert "TRUNCATED" in result.stdout
