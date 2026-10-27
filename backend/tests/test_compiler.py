"""Unit tests for the C++17 compilation engine."""

import subprocess
import tempfile
from pathlib import Path
from unittest.mock import patch

from app.execution.compiler import compile_cpp_source, get_default_compiler, sanitize_compiler_output


def test_sanitize_compiler_output() -> None:
    """Verify local temporary directories are sanitized from compiler diagnostics."""
    fake_dir = Path("C:/Users/secret_user/AppData/Local/Temp/build_123")
    raw_diag = f"Error in C:/Users/secret_user/AppData/Local/Temp/build_123/solution.cpp:4:1: error: expected ';'"
    sanitized = sanitize_compiler_output(raw_diag, fake_dir)
    assert "secret_user" not in sanitized
    assert "[source_dir]/solution.cpp" in sanitized


def test_compile_valid_cpp_source() -> None:
    """Verify compiling a valid C++17 snippet succeeds and produces an executable binary."""
    valid_source = """
    #include <iostream>
    int main() {
        std::cout << "OK\\n";
        return 0;
    }
    """
    with tempfile.TemporaryDirectory(prefix="test_comp_valid_") as tmp_dir:
        result = compile_cpp_source(valid_source, tmp_dir, binary_name="test_valid")
        assert result.success is True
        assert result.return_code == 0
        assert result.binary_path is not None
        assert Path(result.binary_path).exists()
        assert result.duration_ms > 0


def test_compile_invalid_cpp_source() -> None:
    """Verify compilation failure captures exit code, stderr, and failure flag."""
    invalid_source = """
    #include <iostream>
    int main() {
        this_is_a_syntax_error_12345;;;
        return 0;
    }
    """
    with tempfile.TemporaryDirectory(prefix="test_comp_invalid_") as tmp_dir:
        result = compile_cpp_source(invalid_source, tmp_dir, binary_name="test_invalid")
        assert result.success is False
        assert result.return_code != 0
        assert "Compilation failed" in (result.error_message or "")
        assert result.stderr != ""


def test_compile_missing_compiler() -> None:
    """Verify graceful error reporting when compiler binary is not found."""
    with tempfile.TemporaryDirectory(prefix="test_comp_nocomp_") as tmp_dir:
        result = compile_cpp_source("int main() { return 0; }", tmp_dir, compiler_cmd="non_existent_compiler_xyz")
        assert result.success is False
        assert result.return_code == -1
        assert "not found" in (result.error_message or "")


def test_compile_timeout_handling() -> None:
    """Verify compilation timeout is caught and reported cleanly."""
    with tempfile.TemporaryDirectory(prefix="test_comp_timeout_") as tmp_dir:
        with patch("subprocess.run", side_effect=subprocess.TimeoutExpired(cmd="g++", timeout=1.0)):
            result = compile_cpp_source("int main() { return 0; }", tmp_dir, timeout=1.0)
            assert result.success is False
            assert result.timed_out is True
            assert result.return_code == -1
            assert "timed out after 1.0 seconds" in (result.error_message or "")


def test_get_default_compiler_prefers_cxx_env() -> None:
    """Verify get_default_compiler honors CXX environment variable if present."""
    with patch.dict("os.environ", {"CXX": "clang++"}):
        with patch("shutil.which", return_value="/usr/bin/clang++"):
            assert get_default_compiler() == "clang++"
