"""Subprocess execution runner for compiled C++ algorithmic binaries."""

import json
import subprocess
import time
from pathlib import Path
from typing import Any

from app.models.execution import ExecutionResult, ExecutionStatus


def execute_binary(
    binary_path: str | Path,
    input_text: str = "",
    test_case_id: str = "tc-0",
    timeout: float = 2.0,
    max_output_bytes: int = 256 * 1024,
) -> ExecutionResult:
    """Execute a compiled C++ binary with supplied input, capturing structured output and diagnostics.

    Args:
        binary_path: Path to the executable binary.
        input_text: Standard input stream payload for the process.
        test_case_id: Identifier of the test case being run.
        timeout: Maximum wall-clock time in seconds before aborting.
        max_output_bytes: Maximum allowed stdout size in bytes.

    Returns:
        ExecutionResult: Telemetry, status, return code, and parsed output.
    """
    bin_file = Path(binary_path).resolve()
    if not bin_file.exists():
        return ExecutionResult(
            test_case_id=test_case_id,
            status=ExecutionStatus.RUNTIME_ERROR,
            error_message=f"Executable binary not found at '{bin_file}'.",
            return_code=-1,
        )

    start_time = time.perf_counter()
    try:
        proc = subprocess.run(
            [str(bin_file)],
            input=input_text,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=str(bin_file.parent),
        )
        duration_ms = (time.perf_counter() - start_time) * 1000

        stdout = proc.stdout or ""
        stderr = proc.stderr or ""

        # Check output size limits
        if len(stdout.encode("utf-8")) > max_output_bytes:
            return ExecutionResult(
                test_case_id=test_case_id,
                status=ExecutionStatus.OUTPUT_LIMIT_EXCEEDED,
                stdout=stdout[:2048] + "\n... [TRUNCATED DUE TO SIZE LIMIT]",
                stderr=stderr,
                return_code=proc.returncode,
                execution_time_ms=duration_ms,
                error_message=f"Output exceeded limit of {max_output_bytes} bytes.",
            )

        if proc.returncode != 0:
            return ExecutionResult(
                test_case_id=test_case_id,
                status=ExecutionStatus.RUNTIME_ERROR,
                stdout=stdout,
                stderr=stderr,
                return_code=proc.returncode,
                execution_time_ms=duration_ms,
                error_message=f"Process exited with non-zero status {proc.returncode}.",
            )

        # Parse JSON output from harness
        raw_trimmed = stdout.strip()
        parsed_val: Any = None
        if raw_trimmed:
            try:
                parsed_val = json.loads(raw_trimmed)
            except json.JSONDecodeError:
                # If output contains preamble or extra lines, attempt to find JSON on the last non-empty line
                lines = [line.strip() for line in raw_trimmed.splitlines() if line.strip()]
                if lines:
                    try:
                        parsed_val = json.loads(lines[-1])
                    except json.JSONDecodeError:
                        parsed_val = None

        return ExecutionResult(
            test_case_id=test_case_id,
            status=ExecutionStatus.SUCCESS,
            stdout=stdout,
            stderr=stderr,
            return_code=0,
            execution_time_ms=duration_ms,
            parsed_output=parsed_val,
            raw_output=raw_trimmed,
        )

    except subprocess.TimeoutExpired:
        duration_ms = (time.perf_counter() - start_time) * 1000
        return ExecutionResult(
            test_case_id=test_case_id,
            status=ExecutionStatus.TIMEOUT,
            timed_out=True,
            execution_time_ms=duration_ms,
            return_code=-1,
            error_message=f"Execution timed out after {timeout} seconds.",
        )
    except Exception as exc:
        duration_ms = (time.perf_counter() - start_time) * 1000
        return ExecutionResult(
            test_case_id=test_case_id,
            status=ExecutionStatus.RUNTIME_ERROR,
            execution_time_ms=duration_ms,
            return_code=-1,
            error_message=f"Unexpected runner exception: {exc}",
        )
