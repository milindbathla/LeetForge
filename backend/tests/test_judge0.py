"""Comprehensive tests for Judge0 isolated C++ remote execution backend."""

import json
from unittest.mock import MagicMock, patch

import httpx
import pytest

from app.config import Settings
from app.execution.judge0 import (
    Judge0Client,
    Judge0Error,
    Judge0RateLimitError,
    Judge0StatusId,
    Judge0UnavailableError,
    evaluate_with_judge0,
    map_judge0_result_to_execution,
)
from app.graph.nodes import GraphDependencies, GraphNodes
from app.leetcode.schemas import LeetCodeProblem, ProblemExample
from app.models.evaluation import EvaluationSummary, VerificationVerdict
from app.models.execution import ExecutionStatus
from app.models.solution import AlgorithmSolution, SolutionGenerationResult
from app.models.test_case import (
    ComparisonStrategy,
    HarnessContract,
    TestCase,
    TestGenerationResult,
)


# --- Test Fixtures ---

@pytest.fixture
def two_sum_solutions() -> SolutionGenerationResult:
    return SolutionGenerationResult(
        problem_id=1,
        title="Two Sum",
        slug="two-sum",
        brute_force=AlgorithmSolution(
            approach_name="Brute Force",
            time_complexity="O(n^2)",
            space_complexity="O(1)",
            code=(
                "class Solution {\npublic:\n"
                "    vector<int> twoSum(vector<int>& nums, int target) {\n"
                "        for (int i = 0; i < nums.size(); ++i) {\n"
                "            for (int j = i + 1; j < nums.size(); ++j) {\n"
                "                if (nums[i] + nums[j] == target) return {i, j};\n"
                "            }\n"
                "        }\n"
                "        return {};\n"
                "    }\n};"
            ),
            explanation="Check every pair.",
        ),
        optimized=AlgorithmSolution(
            approach_name="Hash Map",
            time_complexity="O(n)",
            space_complexity="O(n)",
            code=(
                "class Solution {\npublic:\n"
                "    vector<int> twoSum(vector<int>& nums, int target) {\n"
                "        unordered_map<int, int> seen;\n"
                "        for (int i = 0; i < nums.size(); ++i) {\n"
                "            int comp = target - nums[i];\n"
                "            if (seen.count(comp)) return {seen[comp], i};\n"
                "            seen[nums[i]] = i;\n"
                "        }\n"
                "        return {};\n"
                "    }\n};"
            ),
            explanation="One-pass hash map.",
        ),
    )


@pytest.fixture
def two_sum_tests() -> TestGenerationResult:
    contract = HarnessContract(
        problem_id=1,
        method_name="twoSum",
        argument_types=["vector<int>", "int"],
        return_type="vector<int>",
        comparison_strategy=ComparisonStrategy.EXACT_MATCH,
        is_supported_for_execution=True,
    )
    cases = [
        TestCase(
            id="official-1",
            name="Official Example 1",
            category="official_example",
            input_data="nums = [2,7,11,15], target = 9",
            expected_output="[0, 1]",
            expected_output_status="official",
            source="official_example",
        ),
        TestCase(
            id="ai-1",
            name="AI Edge Case: Small input",
            category="edge_case",
            input_data="nums = [3, 3], target = 6",
            expected_output="[0, 1]",
            expected_output_status="unverified",
            source="ai_generated",
        ),
    ]
    return TestGenerationResult(
        problem_id=1,
        test_cases=cases,
        total_cases=len(cases),
        official_count=1,
        ai_generated_count=1,
        harness_contract=contract,
    )


@pytest.fixture
def median_solutions() -> SolutionGenerationResult:
    return SolutionGenerationResult(
        problem_id=4,
        title="Median of Two Sorted Arrays",
        slug="median-of-two-sorted-arrays",
        brute_force=AlgorithmSolution(
            approach_name="Merge",
            time_complexity="O(m+n)",
            space_complexity="O(m+n)",
            code=(
                "class Solution {\npublic:\n"
                "    double findMedianSortedArrays(vector<int>& nums1, vector<int>& nums2) {\n"
                "        vector<int> merged = nums1;\n"
                "        merged.insert(merged.end(), nums2.begin(), nums2.end());\n"
                "        sort(merged.begin(), merged.end());\n"
                "        int n = merged.size();\n"
                "        if (n % 2 == 1) return merged[n / 2];\n"
                "        return (merged[n / 2 - 1] + merged[n / 2]) / 2.0;\n"
                "    }\n};"
            ),
            explanation="Merge and sort.",
        ),
        optimized=AlgorithmSolution(
            approach_name="Binary Search",
            time_complexity="O(log(min(m,n)))",
            space_complexity="O(1)",
            code=(
                "class Solution {\npublic:\n"
                "    double findMedianSortedArrays(vector<int>& nums1, vector<int>& nums2) {\n"
                "        vector<int> merged = nums1;\n"
                "        merged.insert(merged.end(), nums2.begin(), nums2.end());\n"
                "        sort(merged.begin(), merged.end());\n"
                "        int n = merged.size();\n"
                "        if (n % 2 == 1) return merged[n / 2];\n"
                "        return (merged[n / 2 - 1] + merged[n / 2]) / 2.0;\n"
                "    }\n};"
            ),
            explanation="Merge and sort simulation.",
        ),
    )


@pytest.fixture
def median_tests() -> TestGenerationResult:
    contract = HarnessContract(
        problem_id=4,
        method_name="findMedianSortedArrays",
        argument_types=["vector<int>", "vector<int>"],
        return_type="double",
        comparison_strategy=ComparisonStrategy.FLOAT_TOLERANCE,
        is_supported_for_execution=True,
    )
    cases = [
        TestCase(
            id="official-1",
            name="Official Example 1",
            category="official_example",
            input_data="nums1 = [1, 3], nums2 = [2]",
            expected_output="2.00000",
            expected_output_status="official",
            source="official_example",
        ),
        TestCase(
            id="official-2",
            name="Official Example 2",
            category="official_example",
            input_data="nums1 = [1, 2], nums2 = [3, 4]",
            expected_output="2.50000",
            expected_output_status="official",
            source="official_example",
        ),
    ]
    return TestGenerationResult(
        problem_id=4,
        test_cases=cases,
        total_cases=len(cases),
        official_count=2,
        ai_generated_count=0,
        harness_contract=contract,
    )


@pytest.fixture
def palindrome_solutions() -> SolutionGenerationResult:
    return SolutionGenerationResult(
        problem_id=5,
        title="Longest Palindromic Substring",
        slug="longest-palindromic-substring",
        brute_force=AlgorithmSolution(
            approach_name="Brute Force",
            time_complexity="O(n^3)",
            space_complexity="O(1)",
            code="class Solution { public: string longestPalindrome(string s) { return s.substr(0, 1); } };",
            explanation="Brute force.",
        ),
        optimized=AlgorithmSolution(
            approach_name="Expand Around Centers",
            time_complexity="O(n^2)",
            space_complexity="O(1)",
            code=(
                "class Solution {\npublic:\n"
                "    string longestPalindrome(string s) {\n"
                "        if (s.empty()) return \"\";\n"
                "        int start = 0, max_len = 1;\n"
                "        for (int i = 0; i < s.length(); ++i) {\n"
                "            for (int j = 0; j <= 1; ++j) {\n"
                "                int l = i, r = i + j;\n"
                "                while (l >= 0 && r < s.length() && s[l] == s[r]) {\n"
                "                    if (r - l + 1 > max_len) {\n"
                "                        start = l;\n"
                "                        max_len = r - l + 1;\n"
                "                    }\n"
                "                    l--; r++;\n"
                "                }\n"
                "            }\n"
                "        }\n"
                "        return s.substr(start, max_len);\n"
                "    }\n};"
            ),
            explanation="Center expansion.",
        ),
    )


@pytest.fixture
def palindrome_tests() -> TestGenerationResult:
    contract = HarnessContract(
        problem_id=5,
        method_name="longestPalindrome",
        argument_types=["string"],
        return_type="string",
        comparison_strategy=ComparisonStrategy.EXACT_MATCH,
        is_supported_for_execution=True,
    )
    cases = [
        TestCase(
            id="official-1",
            name="Official Example 1",
            category="official_example",
            input_data='s = "babad"',
            expected_output='"bab"',
            expected_output_status="official",
            source="official_example",
        ),
    ]
    return TestGenerationResult(
        problem_id=5,
        test_cases=cases,
        total_cases=1,
        official_count=1,
        ai_generated_count=0,
        harness_contract=contract,
    )


# --- 1. Configuration & Headers Tests ---

def test_judge0_config_detection() -> None:
    """Test configuration flags and effective backend detection."""
    # Default settings (no execution)
    s1 = Settings(execution_backend="none", enable_code_execution=False)
    assert s1.effective_execution_backend == "none"
    assert not s1.is_execution_enabled
    assert not s1.is_judge0_configured

    # Judge0 configured
    s2 = Settings(
        execution_backend="judge0",
        judge0_api_url="https://judge0-ce.p.rapidapi.com",
        judge0_api_key="secret-rapidapi-key",
        enable_code_execution=False,
    )
    assert s2.effective_execution_backend == "judge0"
    assert s2.is_execution_enabled
    assert s2.is_judge0_configured
    assert s2.get_judge0_api_key() == "secret-rapidapi-key"

    # Local execution configured
    s3 = Settings(execution_backend="local", enable_code_execution=True)
    assert s3.effective_execution_backend == "local"
    assert s3.is_execution_enabled

    # Backward compatibility: ENABLE_CODE_EXECUTION=true defaults to local when backend unset
    s4 = Settings(execution_backend="none", enable_code_execution=True)
    assert s4.effective_execution_backend == "local"
    assert s4.is_execution_enabled


def test_judge0_headers_rapidapi_vs_self_hosted() -> None:
    """Verify headers adapt correctly between RapidAPI and self-hosted Judge0."""
    rapid_client = Judge0Client(
        api_url="https://judge0-ce.p.rapidapi.com",
        api_key="rapid-token-123",
    )
    rapid_headers = rapid_client.build_headers()
    assert rapid_headers["X-RapidAPI-Key"] == "rapid-token-123"
    assert rapid_headers["X-RapidAPI-Host"] == "judge0-ce.p.rapidapi.com"
    assert "X-Auth-Token" not in rapid_headers

    self_hosted = Judge0Client(
        api_url="http://sandbox.internal:2358",
        api_key="self-token-456",
    )
    self_headers = self_hosted.build_headers()
    assert self_headers["X-Auth-Token"] == "self-token-456"
    assert "Bearer self-token-456" in self_headers["Authorization"]
    assert "X-RapidAPI-Key" not in self_headers


def test_judge0_validate_language_id() -> None:
    """Verify /languages validation checks language ID and logs status."""
    mock_transport = httpx.MockTransport(
        lambda req: httpx.Response(
            200,
            json=[
                {"id": 54, "name": "C++ (GCC 9.2.0)"},
                {"id": 105, "name": "C++ (GCC 14.1.0)"},
            ],
        )
    )
    mock_http = httpx.Client(transport=mock_transport)
    client = Judge0Client(api_url="http://mock.judge0", language_id=54, client=mock_http)
    assert client.validate_language_id() is True

    client_bad = Judge0Client(api_url="http://mock.judge0", language_id=999, client=mock_http)
    assert client_bad.validate_language_id() is False


# --- 2. Execution & Verification Tests ---

def test_judge0_successful_compilation_and_execution_two_sum(
    two_sum_solutions: SolutionGenerationResult,
    two_sum_tests: TestGenerationResult,
) -> None:
    """Verify successful execution of LeetCode #1 Two Sum via Judge0."""
    # Mock Judge0 responses: 4 submissions (2 cases x 2 candidates)
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/submissions/batch") and request.method == "POST":
            return httpx.Response(
                201,
                json=[{"token": f"tok-{i}"} for i in range(4)],
            )
        if "submissions/batch" in request.url.path and request.method == "GET":
            return httpx.Response(
                200,
                json={
                    "submissions": [
                        {
                            "token": f"tok-{i}",
                            "status": {"id": Judge0StatusId.ACCEPTED, "description": "Accepted"},
                            "stdout": "[0, 1]\n",
                            "time": "0.005",
                            "compile_output": None,
                        }
                        for i in range(4)
                    ]
                },
            )
        return httpx.Response(404)

    client = Judge0Client(
        api_url="http://mock.judge0",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    summary = evaluate_with_judge0(two_sum_solutions, two_sum_tests, client=client)

    assert summary.overall_verdict == VerificationVerdict.OFFICIAL_EXAMPLES_PASSED
    assert summary.official_cases_evaluated == 1
    assert summary.official_cases_passed == 1
    assert summary.differential_agreements == 2
    assert summary.differential_mismatches == 0
    assert summary.compilation_errors == 0
    assert summary.execution_backend == "judge0"
    assert summary.optimized_report is not None
    assert summary.optimized_report.compiled is True

    # Case provenance
    assert summary.case_evaluations[0].source == "official_example"
    assert summary.case_evaluations[0].expected_output_status == "official"
    assert summary.case_evaluations[0].official_passed is True

    assert summary.case_evaluations[1].source == "ai_generated"
    assert summary.case_evaluations[1].expected_output_status == "unverified"
    assert summary.case_evaluations[1].differential_agreement is True


def test_judge0_median_float_tolerance(
    median_solutions: SolutionGenerationResult,
    median_tests: TestGenerationResult,
) -> None:
    """Verify LeetCode #4 Median of Two Sorted Arrays passes with float tolerance in Judge0."""
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/submissions/batch") and request.method == "POST":
            return httpx.Response(201, json=[{"token": f"tok-{i}"} for i in range(4)])
        if "submissions/batch" in request.url.path and request.method == "GET":
            # Output with slight float difference within 1e-5 epsilon
            outputs = ["2.0000001\n", "2.5000000\n", "2.0000000\n", "2.5000001\n"]
            return httpx.Response(
                200,
                json={
                    "submissions": [
                        {
                            "token": f"tok-{i}",
                            "status": {"id": Judge0StatusId.ACCEPTED, "description": "Accepted"},
                            "stdout": outputs[i],
                            "time": "0.008",
                        }
                        for i in range(4)
                    ]
                },
            )
        return httpx.Response(404)

    client = Judge0Client(
        api_url="http://mock.judge0",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    summary = evaluate_with_judge0(median_solutions, median_tests, client=client)

    assert summary.overall_verdict == VerificationVerdict.OFFICIAL_EXAMPLES_PASSED
    assert summary.official_cases_evaluated == 2
    assert summary.official_cases_passed == 2
    assert summary.differential_agreements == 2


def test_judge0_longest_palindromic_substring(
    palindrome_solutions: SolutionGenerationResult,
    palindrome_tests: TestGenerationResult,
) -> None:
    """Verify LeetCode #5 Longest Palindromic Substring passes string comparison."""
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/submissions/batch") and request.method == "POST":
            return httpx.Response(201, json=[{"token": "tok-0"}, {"token": "tok-1"}])
        if "submissions/batch" in request.url.path and request.method == "GET":
            return httpx.Response(
                200,
                json={
                    "submissions": [
                        {"token": "tok-0", "status": {"id": 3}, "stdout": '"bab"\n', "time": "0.002"},
                        {"token": "tok-1", "status": {"id": 3}, "stdout": '"bab"\n', "time": "0.001"},
                    ]
                },
            )
        return httpx.Response(404)

    client = Judge0Client(
        api_url="http://mock.judge0",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    summary = evaluate_with_judge0(palindrome_solutions, palindrome_tests, client=client)

    assert summary.overall_verdict == VerificationVerdict.OFFICIAL_EXAMPLES_PASSED
    assert summary.official_cases_passed == 1
    assert summary.case_evaluations[0].optimized_output == "bab"


def test_judge0_official_fail(
    two_sum_solutions: SolutionGenerationResult,
    two_sum_tests: TestGenerationResult,
) -> None:
    """Verify that wrong output on an official example reports OFFICIAL_EXAMPLE_FAILED."""
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/submissions/batch") and request.method == "POST":
            return httpx.Response(201, json=[{"token": f"tok-{i}"} for i in range(4)])
        if "submissions/batch" in request.url.path and request.method == "GET":
            # Optimized outputs incorrect [1, 2] on official example
            return httpx.Response(
                200,
                json={
                    "submissions": [
                        {"token": "tok-0", "status": {"id": 3}, "stdout": "[1, 2]\n", "time": "0.005"},
                        {"token": "tok-1", "status": {"id": 3}, "stdout": "[0, 1]\n", "time": "0.005"},
                        {"token": "tok-2", "status": {"id": 3}, "stdout": "[0, 1]\n", "time": "0.005"},
                        {"token": "tok-3", "status": {"id": 3}, "stdout": "[0, 1]\n", "time": "0.005"},
                    ]
                },
            )
        return httpx.Response(404)

    client = Judge0Client(
        api_url="http://mock.judge0",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    summary = evaluate_with_judge0(two_sum_solutions, two_sum_tests, client=client)

    assert summary.overall_verdict == VerificationVerdict.OFFICIAL_EXAMPLE_FAILED
    assert summary.official_cases_passed == 0
    assert summary.case_evaluations[0].official_passed is False
    assert summary.case_evaluations[0].verdict == "official_failed"


def test_judge0_differential_mismatch(
    two_sum_solutions: SolutionGenerationResult,
    two_sum_tests: TestGenerationResult,
) -> None:
    """Verify that agreement on official example but disagreement on AI case reports DIFFERENTIAL_MISMATCH."""
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/submissions/batch") and request.method == "POST":
            return httpx.Response(201, json=[{"token": f"tok-{i}"} for i in range(4)])
        if "submissions/batch" in request.url.path and request.method == "GET":
            return httpx.Response(
                200,
                json={
                    "submissions": [
                        # Optimized outputs: [0, 1] on official, [1, 2] on AI case
                        {"token": "tok-0", "status": {"id": 3}, "stdout": "[0, 1]\n", "time": "0.005"},
                        {"token": "tok-1", "status": {"id": 3}, "stdout": "[1, 2]\n", "time": "0.005"},
                        # Baseline outputs: [0, 1] on official, [0, 2] on AI case (mismatch!)
                        {"token": "tok-2", "status": {"id": 3}, "stdout": "[0, 1]\n", "time": "0.005"},
                        {"token": "tok-3", "status": {"id": 3}, "stdout": "[0, 2]\n", "time": "0.005"},
                    ]
                },
            )
        return httpx.Response(404)

    client = Judge0Client(
        api_url="http://mock.judge0",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    summary = evaluate_with_judge0(two_sum_solutions, two_sum_tests, client=client)

    assert summary.overall_verdict == VerificationVerdict.DIFFERENTIAL_MISMATCH
    assert summary.official_cases_passed == 1
    assert summary.differential_mismatches == 1
    assert summary.differential_agreements == 1
    assert summary.case_evaluations[1].differential_agreement is False


def test_judge0_compiler_error(
    two_sum_solutions: SolutionGenerationResult,
    two_sum_tests: TestGenerationResult,
) -> None:
    """Verify Judge0 Compilation Error status is captured and diagnostics preserved."""
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/submissions/batch") and request.method == "POST":
            return httpx.Response(201, json=[{"token": f"tok-{i}"} for i in range(4)])
        if "submissions/batch" in request.url.path and request.method == "GET":
            return httpx.Response(
                200,
                json={
                    "submissions": [
                        {
                            "token": "tok-0",
                            "status": {"id": Judge0StatusId.COMPILATION_ERROR, "description": "Compilation Error"},
                            "stdout": None,
                            "compile_output": "candidate.cpp:12:5: error: 'unordered_map' was not declared\n",
                        },
                        {"token": "tok-1", "status": {"id": 6}, "compile_output": "error\n"},
                        {"token": "tok-2", "status": {"id": 3}, "stdout": "[0, 1]\n"},
                        {"token": "tok-3", "status": {"id": 3}, "stdout": "[0, 1]\n"},
                    ]
                },
            )
        return httpx.Response(404)

    client = Judge0Client(
        api_url="http://mock.judge0",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    summary = evaluate_with_judge0(two_sum_solutions, two_sum_tests, client=client)

    assert summary.overall_verdict == VerificationVerdict.COMPILATION_ERROR
    assert summary.compilation_errors >= 1
    assert summary.optimized_report is not None
    assert summary.optimized_report.compiled is False
    assert "unordered_map" in (summary.optimized_report.compiler_output or "")


def test_judge0_runtime_error(
    two_sum_solutions: SolutionGenerationResult,
    two_sum_tests: TestGenerationResult,
) -> None:
    """Verify runtime aborts in sandbox report RUNTIME_ERROR."""
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/submissions/batch") and request.method == "POST":
            return httpx.Response(201, json=[{"token": f"tok-{i}"} for i in range(4)])
        if "submissions/batch" in request.url.path and request.method == "GET":
            return httpx.Response(
                200,
                json={
                    "submissions": [
                        {
                            "token": "tok-0",
                            "status": {"id": Judge0StatusId.RUNTIME_ERROR_SIGSEGV, "description": "Runtime Error (SIGSEGV)"},
                            "stderr": "Segmentation fault (core dumped)\n",
                            "message": "Segmentation fault",
                        },
                        {"token": "tok-1", "status": {"id": 3}, "stdout": "[0, 1]\n"},
                        {"token": "tok-2", "status": {"id": 3}, "stdout": "[0, 1]\n"},
                        {"token": "tok-3", "status": {"id": 3}, "stdout": "[0, 1]\n"},
                    ]
                },
            )
        return httpx.Response(404)

    client = Judge0Client(
        api_url="http://mock.judge0",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    summary = evaluate_with_judge0(two_sum_solutions, two_sum_tests, client=client)

    assert summary.overall_verdict == VerificationVerdict.RUNTIME_ERROR
    assert summary.runtime_errors >= 1
    assert summary.case_evaluations[0].verdict == "runtime_error"


def test_judge0_timeout(
    two_sum_solutions: SolutionGenerationResult,
    two_sum_tests: TestGenerationResult,
) -> None:
    """Verify TLE status reports TIMEOUT."""
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/submissions/batch") and request.method == "POST":
            return httpx.Response(201, json=[{"token": f"tok-{i}"} for i in range(4)])
        if "submissions/batch" in request.url.path and request.method == "GET":
            return httpx.Response(
                200,
                json={
                    "submissions": [
                        {
                            "token": "tok-0",
                            "status": {"id": Judge0StatusId.TIME_LIMIT_EXCEEDED, "description": "Time Limit Exceeded"},
                            "time": "2.000",
                        },
                        {"token": "tok-1", "status": {"id": 3}, "stdout": "[0, 1]\n"},
                        {"token": "tok-2", "status": {"id": 3}, "stdout": "[0, 1]\n"},
                        {"token": "tok-3", "status": {"id": 3}, "stdout": "[0, 1]\n"},
                    ]
                },
            )
        return httpx.Response(404)

    client = Judge0Client(
        api_url="http://mock.judge0",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    summary = evaluate_with_judge0(two_sum_solutions, two_sum_tests, client=client)

    assert summary.overall_verdict == VerificationVerdict.TIMEOUT
    assert summary.timeouts >= 1
    assert summary.case_evaluations[0].verdict == "timeout"


def test_judge0_rate_limit_and_retries(
    two_sum_solutions: SolutionGenerationResult,
    two_sum_tests: TestGenerationResult,
) -> None:
    """Verify Judge0 HTTP 429 rate limit is handled gracefully without crashing."""
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(429, text="Rate limit exceeded")

    client = Judge0Client(
        api_url="http://mock.judge0",
        max_retries=1,
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    summary = evaluate_with_judge0(two_sum_solutions, two_sum_tests, client=client)

    assert summary.overall_verdict == VerificationVerdict.INCONCLUSIVE
    assert "rate limit" in summary.confidence_assessment.lower()
    assert summary.official_cases_passed == 0
    assert calls >= 2  # Proves retry was attempted


def test_judge0_provider_outage(
    two_sum_solutions: SolutionGenerationResult,
    two_sum_tests: TestGenerationResult,
) -> None:
    """Verify HTTP 503 provider outage returns INCONCLUSIVE without crashing."""
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, text="Service Unavailable")

    client = Judge0Client(
        api_url="http://mock.judge0",
        max_retries=0,
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    summary = evaluate_with_judge0(two_sum_solutions, two_sum_tests, client=client)

    assert summary.overall_verdict == VerificationVerdict.INCONCLUSIVE
    assert "provider error" in summary.notes[0].lower() or "503" in summary.confidence_assessment


def test_judge0_unsupported_type(
    two_sum_solutions: SolutionGenerationResult,
) -> None:
    """Verify unsupported problem category (e.g. pointer/linked list) yields UNSUPPORTED."""
    unsupported_contract = HarnessContract(
        problem_id=206,
        method_name="reverseList",
        argument_types=["ListNode*"],
        return_type="ListNode*",
        is_supported_for_execution=False,
        unsupported_reason="ListNode pointers are outside the MVP supported execution subset.",
    )
    tests = TestGenerationResult(
        problem_id=206,
        test_cases=[],
        total_cases=0,
        official_count=0,
        ai_generated_count=0,
        harness_contract=unsupported_contract,
    )

    summary = evaluate_with_judge0(two_sum_solutions, tests)

    assert summary.overall_verdict == VerificationVerdict.UNSUPPORTED
    assert "unsupported" in summary.confidence_assessment.lower()


def test_no_sandbox_configured(
    two_sum_solutions: SolutionGenerationResult,
    two_sum_tests: TestGenerationResult,
) -> None:
    """Verify that when no sandbox is configured, verdict is NOT_PERFORMED."""
    settings = Settings(execution_backend="none", enable_code_execution=False)
    summary = evaluate_with_judge0(two_sum_solutions, two_sum_tests, settings=settings)

    assert summary.overall_verdict == VerificationVerdict.NOT_PERFORMED
    assert summary.execution_backend == "none"
    assert "not configured" in summary.confidence_assessment.lower()


# --- 3. GraphNodes Integration Tests ---

def test_graph_nodes_evaluate_candidates_selects_judge0(
    two_sum_solutions: SolutionGenerationResult,
    two_sum_tests: TestGenerationResult,
) -> None:
    """Verify GraphNodes.evaluate_candidates delegates to Judge0 when configured."""
    settings = Settings(
        execution_backend="judge0",
        judge0_api_url="https://judge0.example.com",
        enable_code_execution=False,
    )

    mock_eval = MagicMock(return_value=EvaluationSummary(
        problem_id=1,
        overall_verdict=VerificationVerdict.OFFICIAL_EXAMPLES_PASSED,
        confidence_assessment="Evaluated in Judge0",
        execution_backend="judge0",
    ))

    nodes = GraphNodes(GraphDependencies(settings=settings, evaluate_fn=mock_eval))
    state = {
        "problem": LeetCodeProblem(
            problem_id=1,
            title="Two Sum",
            slug="two-sum",
            difficulty="Easy",
            examples=[],
            source_url="https://leetcode.com/problems/two-sum/",
        ),
        "solutions": two_sum_solutions,
        "test_generation": two_sum_tests,
    }

    result = nodes.evaluate_candidates(state)

    assert result["status"] == "running"
    assert result["evaluation"].overall_verdict == VerificationVerdict.OFFICIAL_EXAMPLES_PASSED
    assert mock_eval.called


def test_graph_nodes_generate_tests_restores_count_when_judge0_enabled() -> None:
    """Verify generate_tests restores count=8 when remote Judge0 execution is configured."""
    mock_gen = MagicMock(return_value=TestGenerationResult(
        problem_id=1,
        test_cases=[],
        total_cases=0,
        official_count=0,
        ai_generated_count=0,
    ))

    # Remote sandbox configured
    settings = Settings(
        execution_backend="judge0",
        judge0_api_url="https://judge0.example.com",
        enable_code_execution=False,
    )
    nodes = GraphNodes(GraphDependencies(settings=settings, generate_tests_fn=mock_gen))
    problem = LeetCodeProblem(
        problem_id=1,
        title="Two Sum",
        slug="two-sum",
        difficulty="Easy",
        examples=[],
        source_url="https://leetcode.com/problems/two-sum/",
    )

    nodes.generate_tests({"problem": problem})
    assert mock_gen.call_args[1]["count"] == 8

    # When execution disabled
    mock_gen_disabled = MagicMock(return_value=TestGenerationResult(
        problem_id=1,
        test_cases=[],
        total_cases=0,
        official_count=0,
        ai_generated_count=0,
    ))
    settings_disabled = Settings(execution_backend="none", enable_code_execution=False)
    nodes_disabled = GraphNodes(GraphDependencies(settings=settings_disabled, generate_tests_fn=mock_gen_disabled))
    nodes_disabled.generate_tests({"problem": problem})
    assert mock_gen_disabled.call_args[1]["count"] == 0
