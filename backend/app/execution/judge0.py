"""Isolated Judge0 remote execution backend for safe production C++ evaluation."""

import json
import logging
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any
from urllib.parse import urlparse

import httpx

from app.config import Settings, get_settings
from app.execution.comparator import compare_outputs
from app.execution.exceptions import InvalidInputError, SerializationError, UnsupportedTypeError
from app.execution.harness import generate_harness_code
from app.execution.serializers import (
    normalize_expected_output,
    normalize_test_input,
    serialize_arg_to_line,
)
from app.models.evaluation import EvaluationSummary, TestCaseEvaluation, VerificationVerdict
from app.models.execution import (
    CandidateExecutionReport,
    CompilationResult,
    ExecutionResult,
    ExecutionStatus,
)
from app.models.solution import SolutionGenerationResult
from app.models.test_case import HarnessContract, TestGenerationResult

logger = logging.getLogger(__name__)


class Judge0StatusId:
    """Judge0 API standard status identifiers."""

    IN_QUEUE = 1
    PROCESSING = 2
    ACCEPTED = 3
    WRONG_ANSWER = 4
    TIME_LIMIT_EXCEEDED = 5
    COMPILATION_ERROR = 6
    RUNTIME_ERROR_SIGSEGV = 7
    RUNTIME_ERROR_SIGXFSZ = 8  # Output limit exceeded
    RUNTIME_ERROR_SIGFPE = 9
    RUNTIME_ERROR_SIGABRT = 10
    RUNTIME_ERROR_NZEC = 11  # Non-zero exit code
    RUNTIME_ERROR_OTHER = 12
    INTERNAL_ERROR = 13
    EXEC_FORMAT_ERROR = 14


class Judge0Error(Exception):
    """Base exception for Judge0 execution issues."""


class Judge0RateLimitError(Judge0Error):
    """Raised when Judge0 API rate limits (HTTP 429) are exhausted."""


class Judge0UnavailableError(Judge0Error):
    """Raised when Judge0 API service is unreachable or returns 5xx."""


class Judge0Client:
    """Synchronous HTTP client for interacting with Judge0-compatible execution sandboxes."""

    def __init__(
        self,
        api_url: str,
        api_key: str | None = None,
        api_host: str | None = None,
        language_id: int = 54,
        cpu_time_limit: float = 2.0,
        wall_time_limit: float = 5.0,
        memory_limit_kb: int = 256000,
        max_output_bytes: int = 262144,
        submission_timeout: float = 30.0,
        max_concurrent_submissions: int = 4,
        poll_interval: float = 0.5,
        max_retries: int = 2,
        client: httpx.Client | None = None,
    ) -> None:
        self.api_url = api_url.rstrip("/")
        self.api_key = api_key
        self.api_host = api_host
        self.language_id = language_id
        self.cpu_time_limit = cpu_time_limit
        self.wall_time_limit = wall_time_limit
        self.memory_limit_kb = memory_limit_kb
        self.max_output_bytes = max_output_bytes
        self.submission_timeout = submission_timeout
        self.max_concurrent_submissions = max(1, min(max_concurrent_submissions, 10))
        self.poll_interval = poll_interval
        self.max_retries = max_retries
        self._custom_client = client

    def _get_client(self) -> httpx.Client:
        """Create or return existing httpx client."""
        if self._custom_client is not None:
            return self._custom_client
        return httpx.Client(timeout=httpx.Timeout(15.0, connect=5.0))

    def build_headers(self) -> dict[str, str]:
        """Construct authentication and content headers based on provider configuration."""
        headers: dict[str, str] = {
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        if self.api_key:
            parsed = urlparse(self.api_url)
            host = self.api_host or parsed.netloc
            # Check for RapidAPI endpoints
            if "rapidapi.com" in host.lower() or "rapidapi" in self.api_url.lower():
                headers["X-RapidAPI-Key"] = self.api_key
                headers["X-RapidAPI-Host"] = host
            else:
                # Standard Judge0 token authentication
                headers["X-Auth-Token"] = self.api_key
                headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def validate_language_id(self) -> bool:
        """Validate configured C++ language ID against Judge0 /languages endpoint if reachable."""
        client = self._get_client()
        headers = self.build_headers()
        try:
            resp = client.get(f"{self.api_url}/languages", headers=headers, timeout=5.0)
            if resp.status_code == 200:
                languages = resp.json()
                if isinstance(languages, list):
                    ids = {lang.get("id") for lang in languages if isinstance(lang, dict)}
                    if self.language_id in ids:
                        logger.debug("Judge0 validated C++ language ID %d", self.language_id)
                        return True
                    logger.warning(
                        "Configured language_id %d not found in Judge0 /languages list (%s)",
                        self.language_id,
                        list(ids)[:5],
                    )
                    return False
        except Exception as exc:
            logger.debug("Judge0 /languages validation skipped: %s", exc)
        return True

    def _request_with_retry(
        self,
        method: str,
        endpoint: str,
        json_payload: Any = None,
        params: dict[str, Any] | None = None,
    ) -> httpx.Response:
        """Execute HTTP request with bounded retry on rate limits and network errors."""
        client = self._get_client()
        headers = self.build_headers()
        url = f"{self.api_url}/{endpoint.lstrip('/')}"

        last_exc: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                resp = client.request(
                    method,
                    url,
                    json=json_payload,
                    params=params,
                    headers=headers,
                )
                if resp.status_code == 429:
                    if attempt < self.max_retries:
                        sleep_time = (2 ** attempt) * 0.5
                        logger.warning("Judge0 HTTP 429 Rate Limit. Backing off %.1fs...", sleep_time)
                        time.sleep(sleep_time)
                        continue
                    raise Judge0RateLimitError(
                        "Judge0 API rate limit exceeded (HTTP 429). Execution skipped to protect quota."
                    )
                if resp.status_code >= 500:
                    if attempt < self.max_retries:
                        sleep_time = 0.5
                        logger.warning("Judge0 HTTP %d. Retrying in %.1fs...", resp.status_code, sleep_time)
                        time.sleep(sleep_time)
                        continue
                    raise Judge0UnavailableError(
                        f"Judge0 API error (HTTP {resp.status_code}): {resp.text[:200]}"
                    )
                return resp
            except (httpx.RequestError, httpx.TimeoutException) as exc:
                last_exc = exc
                if attempt < self.max_retries:
                    time.sleep(0.5)
                    continue
                raise Judge0UnavailableError(f"Judge0 connection failed: {exc}") from exc

        raise Judge0UnavailableError(f"Judge0 request failed after retries: {last_exc}")

    def create_submission_payload(self, source_code: str, stdin_text: str) -> dict[str, Any]:
        """Construct standard Judge0 submission payload with sandboxing limits."""
        return {
            "source_code": source_code,
            "language_id": self.language_id,
            "stdin": stdin_text,
            "cpu_time_limit": self.cpu_time_limit,
            "wall_time_limit": self.wall_time_limit,
            "memory_limit": self.memory_limit_kb,
            "max_file_size": 1024,
            "enable_network": False,
        }

    def submit_single(self, payload: dict[str, Any]) -> str:
        """Submit a single job to Judge0, returning its submission token."""
        params = {"base64_encoded": "false", "wait": "false"}
        resp = self._request_with_retry("POST", "submissions", json_payload=payload, params=params)
        if resp.status_code not in (200, 201):
            raise Judge0Error(f"Submission failed (HTTP {resp.status_code}): {resp.text[:200]}")
        data = resp.json()
        token = data.get("token")
        if not token:
            raise Judge0Error(f"Judge0 response missing token: {data}")
        return str(token)

    def submit_batch(self, payloads: list[dict[str, Any]]) -> list[str]:
        """Submit a list of jobs via batch endpoint, falling back to concurrent submissions if unsupported."""
        if not payloads:
            return []

        # Try batch endpoint first
        params = {"base64_encoded": "false"}
        try:
            resp = self._request_with_retry(
                "POST",
                "submissions/batch",
                json_payload={"submissions": payloads},
                params=params,
            )
            if resp.status_code in (200, 201):
                data = resp.json()
                if isinstance(data, list):
                    tokens = [str(item["token"]) for item in data if "token" in item]
                    if len(tokens) == len(payloads):
                        return tokens
        except (Judge0Error, Exception) as exc:
            logger.debug("Judge0 batch submission unavailable, falling back to concurrent single submissions: %s", exc)

        # Fallback to concurrent single submissions
        tokens_map: dict[int, str] = {}
        with ThreadPoolExecutor(max_workers=self.max_concurrent_submissions) as executor:
            futures = {
                executor.submit(self.submit_single, p): idx
                for idx, p in enumerate(payloads)
            }
            for fut in as_completed(futures):
                idx = futures[fut]
                tokens_map[idx] = fut.result()

        return [tokens_map[i] for i in range(len(payloads))]

    def poll_tokens(self, tokens: list[str]) -> dict[str, dict[str, Any]]:
        """Poll Judge0 until all submission tokens reach terminal status or overall deadline expires."""
        results: dict[str, dict[str, Any]] = {}
        pending = set(tokens)
        start_time = time.monotonic()
        deadline = start_time + self.submission_timeout

        while pending and time.monotonic() < deadline:
            # Attempt batch poll if multiple tokens remain
            if len(pending) > 1:
                batch_tokens_str = ",".join(list(pending)[:20])
                params = {"tokens": batch_tokens_str, "base64_encoded": "false"}
                try:
                    resp = self._request_with_retry("GET", "submissions/batch", params=params)
                    if resp.status_code == 200:
                        data = resp.json()
                        sub_list = data.get("submissions") if isinstance(data, dict) else data
                        if isinstance(sub_list, list):
                            for sub in sub_list:
                                t = sub.get("token")
                                status_id = sub.get("status", {}).get("id")
                                if status_id not in (Judge0StatusId.IN_QUEUE, Judge0StatusId.PROCESSING):
                                    results[t] = sub
                                    pending.discard(t)
                            if pending:
                                time.sleep(self.poll_interval)
                            continue
                except Exception as exc:
                    logger.debug("Judge0 batch poll failed, using individual polling: %s", exc)

            # Individual polling for remaining pending tokens
            tokens_to_poll = list(pending)
            for t in tokens_to_poll:
                try:
                    resp = self._request_with_retry(
                        "GET",
                        f"submissions/{t}",
                        params={"base64_encoded": "false"},
                    )
                    if resp.status_code == 200:
                        sub = resp.json()
                        status_id = sub.get("status", {}).get("id")
                        if status_id not in (Judge0StatusId.IN_QUEUE, Judge0StatusId.PROCESSING):
                            results[t] = sub
                            pending.discard(t)
                except Exception as exc:
                    logger.warning("Failed to poll token %s: %s", t, exc)

            if pending:
                time.sleep(self.poll_interval)

        # For any tokens still pending after deadline, synthesize timeout result
        for t in pending:
            results[t] = {
                "token": t,
                "status": {
                    "id": Judge0StatusId.TIME_LIMIT_EXCEEDED,
                    "description": "Time Limit Exceeded",
                },
                "stdout": None,
                "stderr": f"Submission polling timed out after {self.submission_timeout}s.",
                "compile_output": None,
                "message": "Polling timeout reached waiting for Judge0 sandbox result.",
                "time": str(self.wall_time_limit),
            }

        return results


def map_judge0_result_to_execution(
    raw: dict[str, Any],
    test_case_id: str,
    max_output_bytes: int = 262144,
) -> tuple[CompilationResult, ExecutionResult]:
    """Map raw Judge0 submission payload to CompilationResult and ExecutionResult."""
    status_info = raw.get("status") or {}
    status_id = status_info.get("id", 0)
    status_desc = status_info.get("description", "Unknown")

    stdout = raw.get("stdout") or ""
    stderr = raw.get("stderr") or ""
    compile_output = raw.get("compile_output") or ""
    message = raw.get("message") or ""
    exec_time_str = raw.get("time") or "0.0"
    try:
        exec_time_ms = float(exec_time_str) * 1000.0
    except ValueError:
        exec_time_ms = 0.0

    # 1. Compilation Error
    if status_id == Judge0StatusId.COMPILATION_ERROR:
        comp_res = CompilationResult(
            success=False,
            return_code=1,
            stdout=stdout,
            stderr=compile_output,
            duration_ms=exec_time_ms,
            error_message=compile_output.strip() or "C++ compilation failed in sandbox.",
        )
        exec_res = ExecutionResult(
            test_case_id=test_case_id,
            status=ExecutionStatus.RUNTIME_ERROR,
            stdout=stdout,
            stderr=compile_output,
            return_code=1,
            execution_time_ms=exec_time_ms,
            error_message=compile_output.strip() or "Compilation error in sandbox.",
        )
        return comp_res, exec_res

    # 2. Output size check
    if len(stdout.encode("utf-8")) > max_output_bytes or status_id == Judge0StatusId.RUNTIME_ERROR_SIGXFSZ:
        comp_res = CompilationResult(success=True, return_code=0)
        exec_res = ExecutionResult(
            test_case_id=test_case_id,
            status=ExecutionStatus.OUTPUT_LIMIT_EXCEEDED,
            stdout=stdout[:2048] + "\n... [TRUNCATED DUE TO SIZE LIMIT]",
            stderr=stderr,
            return_code=1,
            execution_time_ms=exec_time_ms,
            error_message=f"Output exceeded limit of {max_output_bytes} bytes (SIGXFSZ).",
        )
        return comp_res, exec_res

    # 3. Timeout (Time Limit Exceeded)
    if status_id == Judge0StatusId.TIME_LIMIT_EXCEEDED:
        comp_res = CompilationResult(success=True, return_code=0)
        exec_res = ExecutionResult(
            test_case_id=test_case_id,
            status=ExecutionStatus.TIMEOUT,
            timed_out=True,
            stdout=stdout,
            stderr=stderr,
            return_code=-1,
            execution_time_ms=exec_time_ms,
            error_message="Execution timed out in sandbox (Time Limit Exceeded).",
        )
        return comp_res, exec_res

    # 4. Runtime Error
    if status_id in (
        Judge0StatusId.RUNTIME_ERROR_SIGSEGV,
        Judge0StatusId.RUNTIME_ERROR_SIGFPE,
        Judge0StatusId.RUNTIME_ERROR_SIGABRT,
        Judge0StatusId.RUNTIME_ERROR_NZEC,
        Judge0StatusId.RUNTIME_ERROR_OTHER,
        Judge0StatusId.EXEC_FORMAT_ERROR,
    ):
        err_detail = message or stderr or f"Process terminated with {status_desc}."
        comp_res = CompilationResult(success=True, return_code=0)
        exec_res = ExecutionResult(
            test_case_id=test_case_id,
            status=ExecutionStatus.RUNTIME_ERROR,
            stdout=stdout,
            stderr=stderr,
            return_code=1,
            execution_time_ms=exec_time_ms,
            error_message=err_detail.strip(),
        )
        return comp_res, exec_res

    # 5. Internal Error
    if status_id == Judge0StatusId.INTERNAL_ERROR:
        comp_res = CompilationResult(success=False, return_code=-1, error_message="Judge0 internal error.")
        exec_res = ExecutionResult(
            test_case_id=test_case_id,
            status=ExecutionStatus.RUNTIME_ERROR,
            error_message="Judge0 sandbox experienced an internal error.",
            execution_time_ms=exec_time_ms,
            return_code=-1,
        )
        return comp_res, exec_res

    # 6. Accepted or Output available (Status 3 or 4)
    comp_res = CompilationResult(
        success=True,
        return_code=0,
        duration_ms=exec_time_ms,
        stdout=stdout,
        stderr=stderr,
    )

    # Parse JSON output from C++ harness
    raw_trimmed = stdout.strip()
    parsed_val: Any = None
    if raw_trimmed:
        try:
            parsed_val = json.loads(raw_trimmed)
        except json.JSONDecodeError:
            lines = [line.strip() for line in raw_trimmed.splitlines() if line.strip()]
            if lines:
                try:
                    parsed_val = json.loads(lines[-1])
                except json.JSONDecodeError:
                    parsed_val = None

    exec_res = ExecutionResult(
        test_case_id=test_case_id,
        status=ExecutionStatus.SUCCESS,
        stdout=stdout,
        stderr=stderr,
        return_code=0,
        execution_time_ms=exec_time_ms,
        parsed_output=parsed_val,
        raw_output=raw_trimmed,
    )
    return comp_res, exec_res


def evaluate_with_judge0(
    solution_result: SolutionGenerationResult,
    test_result: TestGenerationResult,
    contract: HarnessContract | None = None,
    settings: Settings | None = None,
    client: Judge0Client | None = None,
) -> EvaluationSummary:
    """Compile and differentially evaluate C++ solution candidates using an isolated Judge0 sandbox.

    Args:
        solution_result: Container with baseline and optimized solutions.
        test_result: Container with official and synthesized test cases.
        contract: Execution contract (defaults to test_result.harness_contract).
        settings: Application settings. If None, loaded from environment.
        client: Optional preconfigured Judge0Client (useful for testing and dependency injection).

    Returns:
        EvaluationSummary: Detailed structured report containing compilation status,
                           official example validation, differential test metrics,
                           and verification verdict.
    """
    cfg = settings or get_settings()
    exec_contract = contract or test_result.harness_contract

    if exec_contract is None:
        return EvaluationSummary(
            problem_id=solution_result.problem_id,
            overall_verdict=VerificationVerdict.UNSUPPORTED,
            confidence_assessment="No harness execution contract was provided or inferred.",
            execution_backend="judge0",
            notes=["Missing execution contract."],
        )

    # 1. Check if problem signature is supported
    if not exec_contract.is_supported_for_execution:
        reason = exec_contract.unsupported_reason or "Problem signature is unsupported for execution."
        return EvaluationSummary(
            problem_id=solution_result.problem_id,
            total_test_cases=len(test_result.test_cases),
            overall_verdict=VerificationVerdict.UNSUPPORTED,
            confidence_assessment=f"Problem signature is unsupported for execution: {reason}",
            execution_backend="judge0",
            notes=[reason],
        )

    # 2. Check if Judge0 is configured
    if client is None:
        if not cfg.is_judge0_configured:
            return EvaluationSummary(
                problem_id=solution_result.problem_id,
                total_test_cases=len(test_result.test_cases),
                overall_verdict=VerificationVerdict.NOT_PERFORMED,
                confidence_assessment="Judge0 execution backend is not configured (JUDGE0_API_URL is missing).",
                execution_backend="none",
                notes=["Remote execution sandbox not configured."],
            )
        client = Judge0Client(
            api_url=cfg.judge0_api_url or "",
            api_key=cfg.get_judge0_api_key(),
            api_host=cfg.judge0_api_host,
            language_id=cfg.judge0_cpp_language_id,
            cpu_time_limit=cfg.judge0_cpu_time_limit,
            wall_time_limit=cfg.judge0_wall_time_limit,
            memory_limit_kb=cfg.judge0_memory_limit_kb,
            max_output_bytes=cfg.judge0_max_output_bytes,
            submission_timeout=cfg.judge0_submission_timeout,
            max_concurrent_submissions=cfg.judge0_max_concurrent_submissions,
            poll_interval=cfg.judge0_poll_interval,
            max_retries=cfg.judge0_max_retries,
        )

    # 3. Generate shared C++ test harness source for both candidates
    try:
        baseline_src = generate_harness_code(solution_result.brute_force.code, exec_contract)
        optimized_src = generate_harness_code(solution_result.optimized.code, exec_contract)
    except UnsupportedTypeError as exc:
        return EvaluationSummary(
            problem_id=solution_result.problem_id,
            total_test_cases=len(test_result.test_cases),
            overall_verdict=VerificationVerdict.UNSUPPORTED,
            confidence_assessment=f"Harness generation failed: {exc}",
            execution_backend="judge0",
            notes=[str(exc)],
        )

    # 4. Prepare inputs for each test case
    valid_test_cases: list[tuple[Any, str]] = []  # (tc, input_payload)
    case_evaluations: list[TestCaseEvaluation] = []

    for tc in test_result.test_cases:
        try:
            args = normalize_test_input(tc.input_data, expected_arg_count=len(exec_contract.argument_types))
            lines = [
                serialize_arg_to_line(val, ctype)
                for val, ctype in zip(args, exec_contract.argument_types)
            ]
            input_payload = "\n".join(lines) + "\n"
            valid_test_cases.append((tc, input_payload))
        except (InvalidInputError, SerializationError) as exc:
            case_evaluations.append(
                TestCaseEvaluation(
                    test_case_id=tc.id,
                    name=tc.name,
                    category=tc.category,
                    source=tc.source,
                    expected_output_status=tc.expected_output_status,
                    verdict="invalid_input",
                    details=f"Failed to normalize test input: {exc}",
                )
            )

    if not valid_test_cases:
        return EvaluationSummary(
            problem_id=solution_result.problem_id,
            total_test_cases=len(test_result.test_cases),
            overall_verdict=VerificationVerdict.INCONCLUSIVE,
            confidence_assessment="No valid test case inputs could be formatted for execution.",
            execution_backend="judge0",
            case_evaluations=case_evaluations,
            notes=["No executable test cases."],
        )

    # 5. Build submission payloads
    # Submit optimized candidate first (or both concurrently)
    opt_payloads = [
        client.create_submission_payload(optimized_src, stdin)
        for _, stdin in valid_test_cases
    ]
    base_payloads = [
        client.create_submission_payload(baseline_src, stdin)
        for _, stdin in valid_test_cases
    ]

    try:
        all_payloads = opt_payloads + base_payloads
        tokens = client.submit_batch(all_payloads)
        token_results = client.poll_tokens(tokens)
    except (Judge0RateLimitError, Judge0UnavailableError) as exc:
        logger.warning("Judge0 API execution failure: %s", exc)
        return EvaluationSummary(
            problem_id=solution_result.problem_id,
            total_test_cases=len(test_result.test_cases),
            overall_verdict=VerificationVerdict.INCONCLUSIVE,
            confidence_assessment=f"Judge0 execution sandbox error: {exc}",
            execution_backend="judge0",
            notes=[f"Judge0 provider error: {exc}"],
        )

    opt_tokens = tokens[: len(opt_payloads)]
    base_tokens = tokens[len(opt_payloads) :]

    # 6. Parse and evaluate outcomes
    opt_comp: CompilationResult = CompilationResult(success=True, return_code=0)
    base_comp: CompilationResult = CompilationResult(success=True, return_code=0)
    opt_results: list[ExecutionResult] = []
    base_results: list[ExecutionResult] = []

    # Map optimized results
    for i, (tc, _) in enumerate(valid_test_cases):
        tok = opt_tokens[i]
        raw = token_results.get(tok, {})
        c_res, e_res = map_judge0_result_to_execution(raw, tc.id, max_output_bytes=client.max_output_bytes)
        opt_results.append(e_res)
        if not c_res.success and opt_comp.success:
            opt_comp = c_res

    # Map baseline results
    for i, (tc, _) in enumerate(valid_test_cases):
        tok = base_tokens[i]
        raw = token_results.get(tok, {})
        c_res, e_res = map_judge0_result_to_execution(raw, tc.id, max_output_bytes=client.max_output_bytes)
        base_results.append(e_res)
        if not c_res.success and base_comp.success:
            base_comp = c_res

    compilation_errors_count = (0 if base_comp.success else 1) + (0 if opt_comp.success else 1)

    # Check for compilation error in optimized candidate
    if not opt_comp.success:
        opt_report = CandidateExecutionReport(
            candidate_type="optimized",
            compilation=opt_comp,
            test_results=opt_results,
            overall_status="compilation_failed",
        )
        base_report = CandidateExecutionReport(
            candidate_type="brute_force",
            compilation=base_comp,
            test_results=base_results,
            overall_status="compiled" if base_comp.success else "compilation_failed",
        )
        return EvaluationSummary(
            problem_id=solution_result.problem_id,
            total_test_cases=len(test_result.test_cases),
            compilation_errors=compilation_errors_count,
            overall_verdict=VerificationVerdict.COMPILATION_ERROR,
            confidence_assessment="Optimized C++ solution candidate failed compilation in Judge0 sandbox.",
            execution_backend="judge0",
            optimized_report=opt_report,
            baseline_report=base_report,
            case_evaluations=case_evaluations,
            notes=[opt_comp.error_message or "Compilation error in optimized candidate."],
        )

    # 7. Differential comparison and official verification
    official_evaluated = 0
    official_passed_count = 0
    ai_evaluated = 0
    diff_compared = 0
    diff_agreements = 0
    diff_mismatches = 0
    runtime_errors_count = 0
    timeouts_count = 0

    for i, (tc, _) in enumerate(valid_test_cases):
        opt_res = opt_results[i]
        base_res = base_results[i] if i < len(base_results) else None

        if opt_res.status == ExecutionStatus.TIMEOUT:
            timeouts_count += 1
        elif opt_res.status in (ExecutionStatus.RUNTIME_ERROR, ExecutionStatus.OUTPUT_LIMIT_EXCEEDED):
            runtime_errors_count += 1

        norm_expected = normalize_expected_output(tc.expected_output)

        # Official example evaluation
        official_passed: bool | None = None
        if tc.source == "official_example" and tc.expected_output_status == "official" and norm_expected is not None:
            official_evaluated += 1
            if opt_res.status == ExecutionStatus.SUCCESS:
                official_passed = compare_outputs(
                    actual=opt_res.parsed_output,
                    expected=norm_expected,
                    strategy=exec_contract.comparison_strategy,
                )
                if official_passed:
                    official_passed_count += 1
            else:
                official_passed = False
        elif tc.source == "ai_generated":
            ai_evaluated += 1

        # Differential evaluation between baseline and optimized
        diff_agreement: bool | None = None
        if (
            base_res is not None
            and base_res.status == ExecutionStatus.SUCCESS
            and opt_res.status == ExecutionStatus.SUCCESS
        ):
            diff_compared += 1
            diff_agreement = compare_outputs(
                actual=base_res.parsed_output,
                expected=opt_res.parsed_output,
                strategy=exec_contract.comparison_strategy,
            )
            if diff_agreement:
                diff_agreements += 1
            else:
                diff_mismatches += 1

        # Determine individual case verdict
        if opt_res.status == ExecutionStatus.TIMEOUT:
            case_verdict = "timeout"
        elif opt_res.status in (ExecutionStatus.RUNTIME_ERROR, ExecutionStatus.OUTPUT_LIMIT_EXCEEDED):
            case_verdict = "runtime_error"
        elif official_passed is False:
            case_verdict = "official_failed"
        elif official_passed is True:
            case_verdict = "official_passed"
        elif diff_agreement is False:
            case_verdict = "differential_mismatch"
        elif diff_agreement is True:
            case_verdict = "differential_agreed"
        else:
            case_verdict = "executed"

        case_evaluations.append(
            TestCaseEvaluation(
                test_case_id=tc.id,
                name=tc.name,
                category=tc.category,
                source=tc.source,
                expected_output_status=tc.expected_output_status,
                baseline_output=base_res.parsed_output if base_res else None,
                optimized_output=opt_res.parsed_output,
                expected_output=norm_expected,
                baseline_status=base_res.status if base_res else None,
                optimized_status=opt_res.status,
                official_passed=official_passed,
                differential_agreement=diff_agreement,
                verdict=case_verdict,
            )
        )

    # 8. Determine overall verdict
    if timeouts_count > 0:
        overall_verdict = VerificationVerdict.TIMEOUT
        confidence = f"Execution timed out on {timeouts_count} test case(s) in Judge0 sandbox."
    elif runtime_errors_count > 0:
        overall_verdict = VerificationVerdict.RUNTIME_ERROR
        confidence = f"Runtime errors encountered on {runtime_errors_count} test case(s) in Judge0 sandbox."
    elif official_evaluated > 0 and official_passed_count < official_evaluated:
        overall_verdict = VerificationVerdict.OFFICIAL_EXAMPLE_FAILED
        confidence = (
            f"Candidate failed {official_evaluated - official_passed_count} of {official_evaluated} "
            f"official LeetCode example(s) in Judge0 sandbox."
        )
    elif official_evaluated > 0 and official_passed_count == official_evaluated:
        if diff_mismatches > 0:
            overall_verdict = VerificationVerdict.DIFFERENTIAL_MISMATCH
            confidence = (
                f"Passed all {official_passed_count} official examples, but baseline and optimized candidates "
                f"disagreed on {diff_mismatches} test case(s) in Judge0 sandbox."
            )
        else:
            overall_verdict = VerificationVerdict.OFFICIAL_EXAMPLES_PASSED
            confidence = (
                f"Passed all {official_passed_count} official examples and observed {diff_agreements} "
                f"differential agreements in Judge0 sandbox. Note: Neither official examples nor differential agreement "
                f"guarantee complete algorithmic correctness across all unobserved inputs."
            )
    elif diff_compared > 0:
        if diff_mismatches > 0:
            overall_verdict = VerificationVerdict.DIFFERENTIAL_MISMATCH
            confidence = f"Differential mismatch observed across {diff_mismatches} of {diff_compared} cases in Judge0 sandbox."
        else:
            overall_verdict = VerificationVerdict.DIFFERENTIAL_AGREEMENT
            confidence = (
                f"Observed {diff_agreements} differential agreements in Judge0 sandbox without official ground truth."
            )
    else:
        overall_verdict = VerificationVerdict.INCONCLUSIVE
        confidence = "Judge0 execution completed with inconclusive evidence."

    opt_report = CandidateExecutionReport(
        candidate_type="optimized",
        compilation=opt_comp,
        test_results=opt_results,
        overall_status="compiled_and_executed",
    )
    base_report = CandidateExecutionReport(
        candidate_type="brute_force",
        compilation=base_comp,
        test_results=base_results,
        overall_status="compiled_and_executed" if base_comp.success else "compilation_failed",
    )

    return EvaluationSummary(
        problem_id=solution_result.problem_id,
        total_test_cases=len(test_result.test_cases),
        official_cases_evaluated=official_evaluated,
        official_cases_passed=official_passed_count,
        ai_cases_evaluated=ai_evaluated,
        differential_cases_compared=diff_compared,
        differential_agreements=diff_agreements,
        differential_mismatches=diff_mismatches,
        compilation_errors=compilation_errors_count,
        runtime_errors=runtime_errors_count,
        timeouts=timeouts_count,
        overall_verdict=overall_verdict,
        confidence_assessment=confidence,
        execution_backend="judge0",
        baseline_report=base_report,
        optimized_report=opt_report,
        case_evaluations=case_evaluations,
    )
