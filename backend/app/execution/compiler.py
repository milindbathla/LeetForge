"""C++17 compilation engine using local toolchains."""

import os
import platform
import shutil
import subprocess
import time
from pathlib import Path

from app.execution.exceptions import (
    CompilationError,
    CompilationTimeoutError,
    CompilerNotFoundError,
)
from app.models.execution import CompilationResult


def get_default_compiler() -> str:
    """Detect available C++ compiler in environment, defaulting to g++."""
    env_cxx = os.environ.get("CXX")
    if env_cxx and shutil.which(env_cxx):
        return env_cxx
    for candidate in ["g++", "clang++", "c++"]:
        if shutil.which(candidate):
            return candidate
    return "g++"


def sanitize_compiler_output(output: str, temp_dir: Path | str) -> str:
    """Sanitize compiler diagnostics to avoid exposing local absolute paths."""
    if not output:
        return ""
    temp_dir_str = str(temp_dir).replace("\\", "/")
    normalized = output.replace("\\", "/")
    sanitized = normalized.replace(temp_dir_str, "[source_dir]")
    return sanitized


def compile_cpp_source(
    source_code: str,
    output_dir: Path | str,
    binary_name: str = "candidate",
    compiler_cmd: str | None = None,
    timeout: float = 30.0,
    optimization_level: str = "-O2",
) -> CompilationResult:
    """Compile C++17 source code to an executable binary in the specified directory.

    Args:
        source_code: C++ source text to compile.
        output_dir: Target directory for source file and resulting binary.
        binary_name: Base name of the output executable.
        compiler_cmd: Explicit compiler binary name (defaults to auto-detected compiler).
        timeout: Maximum compilation time in seconds.
        optimization_level: Optimization flag (e.g. '-O2', '-O0').

    Returns:
        CompilationResult: Structured result containing success flag, exit code, and diagnostics.
    """
    compiler = compiler_cmd or get_default_compiler()
    compiler_path = shutil.which(compiler)
    if not compiler_path:
        return CompilationResult(
            success=False,
            return_code=-1,
            error_message=f"C++ compiler '{compiler}' not found in system PATH.",
        )

    out_dir = Path(output_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    source_path = out_dir / f"{binary_name}.cpp"
    source_path.write_text(source_code, encoding="utf-8")

    exe_suffix = ".exe" if platform.system() == "Windows" else ""
    binary_path = out_dir / f"{binary_name}{exe_suffix}"

    cmd = [
        compiler_path,
        "-std=c++17",
        optimization_level,
        str(source_path),
        "-o",
        str(binary_path),
    ]

    start_time = time.perf_counter()
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=str(out_dir),
        )
        duration_ms = (time.perf_counter() - start_time) * 1000

        sanitized_stdout = sanitize_compiler_output(proc.stdout, out_dir)
        sanitized_stderr = sanitize_compiler_output(proc.stderr, out_dir)

        if proc.returncode != 0:
            return CompilationResult(
                success=False,
                return_code=proc.returncode,
                stdout=sanitized_stdout,
                stderr=sanitized_stderr,
                duration_ms=duration_ms,
                error_message=f"Compilation failed with exit code {proc.returncode}.",
            )

        if not binary_path.exists():
            return CompilationResult(
                success=False,
                return_code=proc.returncode,
                stdout=sanitized_stdout,
                stderr=sanitized_stderr,
                duration_ms=duration_ms,
                error_message="Compiler reported success but binary was not produced.",
            )

        return CompilationResult(
            success=True,
            return_code=0,
            stdout=sanitized_stdout,
            stderr=sanitized_stderr,
            duration_ms=duration_ms,
            binary_path=str(binary_path),
        )

    except subprocess.TimeoutExpired:
        duration_ms = (time.perf_counter() - start_time) * 1000
        return CompilationResult(
            success=False,
            return_code=-1,
            duration_ms=duration_ms,
            timed_out=True,
            error_message=f"Compilation timed out after {timeout} seconds.",
        )
    except FileNotFoundError:
        return CompilationResult(
            success=False,
            return_code=-1,
            error_message=f"Compiler binary '{compiler}' was not found at execution time.",
        )
    except Exception as exc:
        duration_ms = (time.perf_counter() - start_time) * 1000
        return CompilationResult(
            success=False,
            return_code=-1,
            duration_ms=duration_ms,
            error_message=f"Unexpected error during compilation: {exc}",
        )
