# LeetForge

> *Forge. Test. Refine.*

LeetForge is an agentic AI-powered algorithmic problem-solving platform designed to retrieve LeetCode problems, generate both brute-force and optimized C++17 solutions, validate them against evidence-based test cases through an isolated execution environment, attempt self-repair upon failure, and present clear complexity and verification diagnostics.

---

## Architecture & Roadmap Overview

LeetForge follows a strict **backend-first** development strategy. The project roadmap is maintained in [`plan.md`](plan.md).

* **Phase 1: Backend Foundation & LangChain Integration** (Completed)
* **Phase 2: LeetCode Problem Retrieval & Ingestion** (Completed)
* **Phase 3: LangChain Solution & Test Generation** (Completed)
* **Phase 4: C++17 Code Execution & Differential Evaluation** (Completed)
* **Phase 5: LangGraph Workflow Orchestration** (Completed)
* **Phase 6: LangGraph Reflection & Self-Correction** (Completed)
* **Phase 7: REST API, SSE Streaming & Contracts** (Completed)
* **Phase 8: Complete Frontend Development, UI & Hardening** (Completed)

---

## Technology Stack

### Backend
* **Language:** Python 3.12+
* **C++ Toolchain (Local Dev):** GCC/g++ (C++17 standard, `-O2`)
* **Execution Sandboxing (Production):** Judge0 CE / RapidAPI Judge0 Isolated Remote Sandbox
* **Web Framework:** FastAPI (typed REST framework)
* **ASGI Server:** Uvicorn (standard async runtime bound to `127.0.0.1`)
* **LLM Application Layer:** LangChain (`langchain-core`, `langchain-google-genai`)
* **Workflow Orchestration:** LangGraph (StateGraph nodes, conditional edges, self-repair loop)
* **Model Provider:** Google Gemini (`gemini-2.5-flash` / `gemini-1.5-flash`)
* **Data Validation & Settings:** Pydantic v2 & Pydantic Settings
* **Testing:** Pytest (246 automated tests)

### Frontend
* **Core:** React 19, TypeScript, Vite
* **Styling:** Tailwind CSS v4 with dark-first developer IDE design tokens
* **Routing:** React Router v7
* **Data Fetching:** TanStack Query v5 & Server-Sent Events (SSE) with deduplication
* **Code Visualization:** Monaco Editor (`@monaco-editor/react`) in read-only C++ mode
* **Icons:** Lucide React
* **Testing:** Vitest & React Testing Library (49 automated tests)

---

## Backend Directory Structure

```text
LeetForge/
├── plan.md                       # Living architectural roadmap and acceptance gates
├── README.md                     # Project overview and setup documentation
├── .gitignore                    # Git ignore file (excludes secrets and build artifacts)
├── .env.example                  # Template configuration with safe placeholders
└── backend/
    ├── pyproject.toml            # Project metadata and dependencies
    ├── app/
    │   ├── __init__.py           # App package marker
    │   ├── main.py               # FastAPI application factory and /health endpoint
    │   ├── config.py             # Pydantic Settings central configuration
    │   ├── llm/
    │   │   ├── __init__.py       # LLM package marker
    │   │   ├── client.py         # ChatGoogleGenerativeAI factory and structured LLM adapter
    │   │   └── schemas.py        # Pydantic models for structured output validation
    │   ├── leetcode/
    │   │   ├── __init__.py       # LeetCode package exports
    │   │   ├── client.py         # LeetCode API client with caching, retries, and GraphQL queries
    │   │   ├── schemas.py        # Pydantic domain models (LeetCodeProblem, ProblemExample, etc.)
    │   │   ├── parser.py         # HTML normalization, constraint, and example extraction
    │   │   └── exceptions.py     # Custom error hierarchy (429, 403, 500, timeouts, invalid IDs)
    │   ├── models/
    │   │   ├── __init__.py       # Models package marker
    │   │   ├── solution.py       # Pydantic models for C++17 solution candidates & generation results
    │   │   ├── test_case.py      # Pydantic models for test cases, provenance, & execution contract
    │   │   ├── execution.py      # Pydantic models for compilation & execution results
    │   │   └── evaluation.py     # Pydantic models for differential evaluation & verdicts
    │   ├── agents/
    │   │   ├── __init__.py       # Agents package marker
    │   │   ├── prompts.py        # Reusable LangChain ChatPromptTemplates for generation
    │   │   ├── solution_generator.py # Baseline brute-force & optimized C++17 solution generator
    │   │   └── test_generator.py # Official example extractor, AI test synthesizer, & harness inferrer
    │   └── execution/
    │       ├── __init__.py       # Execution package exports
    │       ├── compiler.py       # C++17 compiler engine with timeouts & path sanitization
    │       ├── runner.py         # Subprocess execution runner with memory & output bounds
    │       ├── harness.py        # Deterministic C++17 test harness code generator
    │       ├── serializers.py    # Canonical input/output normalizers and JSON serializers
    │       ├── comparator.py     # Output comparator (exact, order-insensitive, float tolerance)
    │       ├── evaluator.py      # Differential evaluator running baseline & optimized candidates
    │       └── exceptions.py     # Execution-specific exception hierarchy
    │   └── graph/
    │       ├── __init__.py       # Graph package exports
    │       ├── state.py          # LeetForgeState TypedDict, reducers, and serialization
    │       ├── nodes.py          # GraphNodes and GraphDependencies injection container
    │       ├── routing.py        # Deterministic conditional routing functions
    │       ├── workflow.py       # StateGraph definition, compilation, and helper methods
    │       └── exceptions.py     # Graph-specific error hierarchy
    ├── scripts/
    │   ├── test_gemini.py        # Manual diagnostic script for live Gemini verification
    │   ├── test_leetcode.py      # Manual diagnostic script for live LeetCode ingestion
    │   ├── test_generation.py    # Manual diagnostic script for live solution & test generation
    │   ├── test_execution.py     # Manual diagnostic script for live compilation & evaluation
    │   └── test_workflow.py      # Manual diagnostic script for live LangGraph workflow
    └── tests/
        ├── __init__.py           # Tests package marker
        ├── test_config.py        # Configuration and secret handling tests
        ├── test_health.py        # FastAPI health check and startup tests
        ├── test_llm.py           # LangChain client and mock structured-output tests
        ├── test_leetcode_schemas.py # LeetCode Pydantic schema validation tests
        ├── test_leetcode_parser.py  # HTML parsing, constraint, and example extraction tests
        ├── test_leetcode_client.py  # LeetCode client mocked tests (caching, retries, errors)
        ├── test_generation_schemas.py # Solution & test case Pydantic validation tests
        ├── test_solution_generator.py # Solution generator mocked tests (retries, signatures, warnings)
        ├── test_test_generator.py     # Test generator & harness contract inference tests
        ├── test_compiler.py      # C++17 compiler tests (valid/invalid source, timeouts, missing compiler)
        ├── test_runner.py        # Subprocess runner tests (timeouts, exit codes, output limits)
        ├── test_serializers.py   # Serializers and argument normalizers tests
        ├── test_harness.py       # Deterministic harness generator tests across signatures
        ├── test_comparator.py    # Output comparator tests (exact, order-insensitive, tolerances)
        ├── test_evaluator.py     # Differential evaluator unit tests with mocked runners
        ├── test_execution_integration.py # Real C++ compilation and execution integration tests
        ├── test_phase4_regressions.py    # Phase 4 integration regression test suite
        ├── test_graph_state.py   # LangGraph state schema, defaults, and serialization tests
        ├── test_graph_nodes.py   # LangGraph individual node execution & dependency tests
        ├── test_graph_routing.py # LangGraph conditional edge routing tests
        ├── test_graph_workflow.py # LangGraph workflow compilation, checkpointing, and streaming tests
        ├── test_graph_integration.py # LangGraph deterministic end-to-end integration with real C++
        └── fixtures/
            └── leetcode/         # Offline problem fixtures
                ├── two_sum.json
                ├── valid_parentheses.json
                └── binary_tree_inorder.json
```


---

## Setup Instructions

### 1. Prerequisites

* Python 3.12 or higher
* Git

### 2. Create and Activate Virtual Environment

From the `backend/` directory:

```bash
# Windows (PowerShell)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Linux / macOS
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Backend Dependencies

```bash
pip install -e .[dev]
```

---

## Environment Configuration

Copy `.env.example` to `.env` at the repository root or inside `backend/`:

```bash
cp .env.example .env
```

### Supported Environment Variables

| Variable | Description | Default | Required for `/health`? |
|---|---|---|:---:|
| `GEMINI_API_KEY` | Google Gemini API key from [Google AI Studio](https://aistudio.google.com/) | `None` | No |
| `GEMINI_MODEL` | Gemini model identifier | `gemini-2.5-flash` | No |
| `APP_ENV` | Application environment (`development`, `staging`, `production`) | `development` | No |
| `LOG_LEVEL` | Logging level (`DEBUG`, `INFO`, `WARNING`, `ERROR`) | `INFO` | No |
| `ENABLE_CODE_EXECUTION` | Explicit security gate for local C++ compilation/execution | `false` | No |
| `EXECUTION_BACKEND` | Active execution backend (`none`, `judge0`, or `local`) | `none` | No |
| `JUDGE0_API_URL` | Base URL for Judge0 CE or RapidAPI endpoint | `None` | No |
| `JUDGE0_API_KEY` | Optional API key / token for Judge0 / RapidAPI provider | `None` | No |
| `JUDGE0_API_HOST` | Optional host header override (for RapidAPI endpoints) | `None` | No |
| `JUDGE0_CPP_LANGUAGE_ID` | Judge0 language ID for C++17 (`54` for GCC 9.2, `105` for GCC 14) | `54` | No |
| `JUDGE0_CPU_TIME_LIMIT` | Sandbox CPU time limit per test case (seconds) | `2.0` | No |
| `JUDGE0_WALL_TIME_LIMIT` | Sandbox wall-clock time limit per test case (seconds) | `5.0` | No |
| `JUDGE0_MEMORY_LIMIT_KB` | Sandbox RAM limit in KB (default: 256MB) | `256000` | No |
| `JUDGE0_MAX_OUTPUT_BYTES` | Maximum stdout output bytes captured before truncation | `262144` | No |
| `MAX_CONCURRENT_JOBS` | Maximum concurrent background solve pipelines | `2` | No |
| `MAX_REPAIR_BUDGET` | Maximum reflection repair loop iterations | `3` | No |

> **Security Note:** Never commit `.env` or files containing actual API keys to version control. Keys are protected in code using Pydantic's `SecretStr` and masked in logs/string representations. All Judge0 credentials and execution settings are backend-only and never exposed to the frontend.

---

## Running the Application

Start the FastAPI application with Uvicorn:

```bash
# From the backend directory
uvicorn app.main:app --reload --port 8000
```

Verify service health:

```bash
curl http://127.0.0.1:8000/health
```

Expected response:

```json
{
  "status": "healthy",
  "service": "LeetForge Backend"
}
```

Interactive OpenAPI documentation is available at `http://127.0.0.1:8000/docs` in development mode.

---

## Running Tests

All 105 unit and integration tests run completely offline without internet access or live credentials:

```bash
# From the backend directory
pytest -v

# From the repository root
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -v
```

### Test Coverage (105 Tests Total)

* **Test Group A (`test_health.py`):** FastAPI `/health` endpoint status, payload contract validation, and startup without credentials (3 tests).
* **Test Group B (`test_config.py`):** Environment variable loading, fallback alias support (`GOOGLE_API_KEY`), missing credentials handling, and secret masking (6 tests).
* **Test Group C (`test_llm.py`):** Model configuration, model override parameters, mockable adapters, Pydantic structured output validation, and rejection of malformed outputs (7 tests).
* **Test Group D (`test_leetcode_schemas.py`):** Domain model validation for `LeetCodeProblem`, `ProblemMetadata`, `ProblemExample`, and `CodeSnippet` (5 tests).
* **Test Group E (`test_leetcode_parser.py`):** HTML to plain text conversion, mathematical exponent conversion (`10^4`), list formatting, constraint extraction, and structured example extraction across multiple LeetCode markup styles (`example-block`, `<pre>`, and paragraph sequences) (14 tests).
* **Test Group F (`test_leetcode_client.py`):** Frontend ID to slug resolution, in-memory caching, GraphQL question retrieval, HTTP 429 rate limit backoff, 403 access restrictions, server error retries (500), timeout retries, and premium-only metadata preservation (12 tests).
* **Test Group G (`test_generation_schemas.py`):** Solution candidate validation, empty code rejection, absence of `main()` validator, markdown fence stripping, test case integrity (rejecting AI cases marked as official), and harness contract schema validation (6 tests).
* **Test Group H (`test_solution_generator.py`):** Prompt formatting, structured LLM generation, transient failure bounded retries, permanent failure handling, and method mismatch detection warnings (4 tests).
* **Test Group I (`test_test_generator.py`):** Official example extraction, AI test case synthesis, test case provenance labeling, bounded retries on model failure, and canonical harness contract inference across array, tree, linked list, in-place, and unsupported problem categories (7 tests).
* **Test Group J (`test_compiler.py`):** C++17 compilation engine, valid/invalid source code, compiler diagnostic path sanitization, timeout detection, and missing compiler handling (6 tests).
* **Test Group K (`test_runner.py`):** Subprocess runner, process execution, timeout handling, non-zero return code detection, stdout JSON parsing, and output size limit enforcement (5 tests).
* **Test Group L (`test_serializers.py`):** C++ type cleaning, input normalization (JSON arrays, argument dicts, LeetCode assignment sequences, unquoted strings), expected output parsing, and typed line serialization (8 tests).
* **Test Group M (`test_harness.py`):** Deterministic C++17 harness generation, two-sum, valid-parentheses, in-place void return, and unsupported category rejection (5 tests).
* **Test Group N (`test_comparator.py`):** Exact match, order-insensitive multiset arrays, float tolerance comparison with NaN/inf handling, and None handling (4 tests).
* **Test Group O (`test_evaluator.py`):** Differential evaluation service unit tests, official example validation, differential agreement, compilation failure reporting, and unsupported problem contracts (5 tests).
* **Test Group P (`test_execution_integration.py`):** End-to-end integration tests compiling and executing real C++17 solutions using local g++ (Two Sum #1, Valid Parentheses #20, and negative test catching buggy solutions) (3 tests).
* **Test Group Q (`test_phase4_regressions.py`):** Dedicated regression suite covering LLM parameter isolation (`target_ai_cases`), C++ parameter normalization across supported types, shared harness compilation with `g++`, official example execution, and graceful degradation on Gemini 503 errors (7 tests).

**Total Test Coverage:** 114 automated backend tests passing across all test groups.

---

## Diagnostics & Verification Scripts

### Deterministic C++ Compilation & Evaluation Verification (Offline)

Verify the complete C++17 compilation, execution, and evaluation pipeline using locally defined solutions (both valid and intentionally buggy) without consuming LLM API calls:

```bash
python backend/scripts/verify_deterministic_twosum.py
```

### Live LangGraph Workflow Orchestration Diagnostic (Phase 5)

Verify end-to-end execution of the compiled LangGraph workflow with streaming updates across problem fetching, solution generation, test synthesis, compilation, differential execution, and final result assembly:

```bash
# Execute LangGraph workflow for Problem #1 (Two Sum)
python backend/scripts/test_workflow.py 1

# Execute LangGraph workflow for Problem #20 (Valid Parentheses)
python backend/scripts/test_workflow.py 20
```

### Live C++ Compilation & Differential Evaluation Diagnostic (Phase 4)

Verify live end-to-end problem ingestion, C++17 solution generation, test synthesis, local compilation with `g++`, and differential evaluation:

```bash
# Evaluate Problem #1 (Two Sum)
python backend/scripts/test_execution.py 1

# Evaluate Problem #20 (Valid Parentheses)
python backend/scripts/test_execution.py 20
```

### Live Solution & Test Generation Diagnostic (Phase 3)

Verify live problem ingestion, C++17 solution generation (baseline & optimized), and intelligent test synthesis:

```bash
# Generate solutions and tests for Problem #1 (Two Sum)
python backend/scripts/test_generation.py 1

# Generate solutions and tests for Problem #20 (Valid Parentheses)
python backend/scripts/test_generation.py 20
```

### Live LeetCode Problem Ingestion Diagnostic (Phase 2)

Verify live retrieval and parsing of any public LeetCode problem:

```bash
# Ingest Problem #1 (Two Sum)
python backend/scripts/test_leetcode.py 1

# Ingest Problem #20 (Valid Parentheses)
python backend/scripts/test_leetcode.py 20
```

### Optional: Live Gemini Diagnostic (Phase 1)

Verify live model connectivity and structured output with Google Gemini:

```bash
python backend/scripts/test_gemini.py
```

---

## C++ Execution & Evaluation Architecture

### Supported Parameter & Return Types (MVP)

| C++ Type | Serialized Format | Supported Forms |
|---|---|---|
| `int`, `long long` | JSON integer | Value, reference, `const&` |
| `bool` | JSON boolean | Value, reference |
| `double` | JSON number | Value, reference |
| `string` | JSON string | Value, reference, `const&` |
| `vector<int>`, `vector<long long>` | JSON array of integers | Value, reference, `const&` |
| `vector<string>` | JSON array of strings | Value, reference, `const&` |
| `vector<vector<int>>` | Nested JSON array | Value, reference, `const&` |
| `void` | Mutated input argument serialized | In-place modification methods |

*Unsupported in MVP:* Pointer-based dynamic graphs/trees (`TreeNode*`, `ListNode*`), interactive problems, concurrency, and multi-method stateful design classes (e.g. `LRUCache`). These are explicitly classified with `is_supported_for_execution=False`.

### Verification Statuses

- `OFFICIAL_EXAMPLES_PASSED`: Candidate matched official LeetCode example outputs and observed differential agreement.
- `OFFICIAL_EXAMPLE_FAILED`: Candidate produced an incorrect answer on an official LeetCode example.
- `DIFFERENTIAL_AGREEMENT`: Baseline and optimized candidates produced equivalent outputs on test inputs. (Not proof of complete algorithmic correctness).
- `DIFFERENTIAL_MISMATCH`: Baseline and optimized candidates returned conflicting outputs on the same test input.
- `COMPILATION_ERROR`: One or both candidate C++ sources failed to compile.
- `RUNTIME_ERROR`: Process aborted, raised unhandled exception, or terminated with non-zero exit code.
- `TIMEOUT`: Execution exceeded the per-case wall-clock time limit (default 2.0s).
- `UNSUPPORTED`: Problem category or data types are outside the supported execution subset.

### Security & Isolation Boundaries

- Generated C++ code is treated as **untrusted**.
- Local subprocess execution targets a temporary workspace with timeouts (compilation: 30s, execution: 2.0s) and output size bounds (256 KB).
- **Security Notice:** Ordinary local subprocess execution on Windows is **NOT a secure multi-tenant sandbox**. The execution engine is internal to the backend and must not be exposed to arbitrary public users without dedicated container or microVM isolation (e.g. gVisor, Firecracker, or Docker with dropped capabilities).

---

## Phase 4 Integration Debugging & Verification

The initial live Phase 4 integration diagnostic revealed two specific integration bugs that have been thoroughly investigated and resolved:

### 1. Gemini Parameter Forwarding Isolation
- **Observed Bug:** Application-level parameter `target_ai_cases` was caught by `**kwargs` in `generate_test_cases()` and leaked into `ChatGoogleGenerativeAI(**kwargs)`, producing `UserWarning: WARNING! target_ai_cases is not default parameter`.
- **Root Cause:** Missing explicit parameter declaration in `generate_test_cases` and unfiltered `**kwargs` forwarding into `get_gemini_client()`.
- **Resolution:**
  - Added explicit `target_ai_cases: int | None = None` parameter to `generate_test_cases`, cleanly overriding requested test count.
  - Implemented `APPLICATION_KWARGS` filtering in `get_gemini_client` (`app/llm/client.py`) and `generate_test_cases` (`app/agents/test_generator.py`) to block application arguments (`target_ai_cases`, `count`, `problem`, `max_attempts`) from reaching model constructors.
  - Added regression test `test_regression_test_a_target_ai_cases_not_forwarded_to_llm_constructor`.

### 2. C++ Parameter Type Normalization
- **Observed Bug:** The harness generator rejected Two Sum starter signatures with `UnsupportedTypeError: Argument type 'vector<int>& nums' is outside the supported execution subset.`
- **Root Cause:** Starter code signatures include parameter identifiers and reference qualifiers (e.g. `vector<int>& nums`), whereas `SUPPORTED_ARG_TYPES` expects canonical serialization types (e.g. `vector<int>`). Additionally, naive comma splitting (`raw_args.split(',')`) was vulnerable to nested template commas.
- **Resolution:**
  - Added bracket-depth-aware `split_cpp_params(params_str)` in `app/execution/serializers.py` to correctly split parameter lists on commas outside `<...>`.
  - Added deterministic `parse_cpp_parameter_decl(param_decl)` in `app/execution/serializers.py` separating parameter declarations into `(type_decl, param_name)` (e.g. `("vector<int>&", "nums")`, `("int", "target")`).
  - Enhanced `clean_cpp_type()` to strip parameter identifiers, `const`/`volatile` qualifiers, and references (`&`), while strictly preserving pointer marks (`*`) so unsupported pointer types remain explicitly rejected.
  - Updated `infer_harness_contract()` to record clean type signatures in `argument_types`.

### 3. Graceful Degradation for Gemini 503 / 429
- **Observed Bug:** During upstream service unavailability (HTTP 503) or rate limit exhaustion (HTTP 429), test generation failed to execute official examples.
- **Resolution:**
  - Bounded retries (default 2) are preserved without infinite loops.
  - Official examples are always retained as verified ground truth.
  - `notes` captures explicit availability status: `AI Test Generation: UNAVAILABLE - Reason: Gemini 503 (temporary service unavailability)` or `Gemini Rate Limit / Quota Exceeded (429 RESOURCE_EXHAUSTED)`.
  - No synthetic cases are fabricated.
  - Compilation and evaluation proceed with official examples alone, achieving valid verification verdicts without mistaking agreement for full proof of correctness.

### 4. Remaining Limitations
- **Pointer/Graph Types:** Pointer-based dynamic data structures (`TreeNode*`, `ListNode*`) remain unsupported for local subprocess execution in MVP and are explicitly classified with `is_supported_for_execution=False`.
- **Stateful/Design Classes:** Interactive or stateful multi-method classes (e.g. `LRUCache`) require custom driver loops and are deferred.
- **Local Isolation:** Subprocess execution relies on OS process controls and timeouts, which is suitable for developer use but requires containerized sandboxing (Docker/gVisor) before public deployment.

---

## Phase 5: LangGraph Workflow Orchestration

Phase 5 introduces a deterministic, state-driven workflow graph using **LangGraph** (`langgraph.graph.StateGraph`) to coordinate all backend services into a unified pipeline.

### Graph Architecture

```text
                    START
                      │
                      ▼
                fetch_problem
                      │
              ┌───────┴────────┐
              │                │
           success          failure
              │                │
              ▼                │
       generate_solutions      │
              │                │
         ┌────┴────┐           │
         │         │           │
       success   failure       │
         │         │           │
         ▼         │           │
       generate_tests          │
         │         │           │
    ┌────┴────┐    │           │
    │         │    │           │
 usable     none/  │           │
 tests   unsupported           │
    │         │    │           │
    ▼         │    │           │
evaluate      │    │           │
    │         │    │           │
    └─────────┴────┴───────────┘
                      │
                      ▼
                finalize_result
                      │
                      ▼
                     END
```

### Shared Graph State (`LeetForgeState`)

The workflow communicates via a strictly typed `TypedDict` (`app.graph.state.LeetForgeState`):

```python
class LeetForgeState(TypedDict, total=False):
    problem_id: int
    problem: LeetCodeProblem | None
    solutions: SolutionGenerationResult | None
    test_generation: TestGenerationResult | None
    evaluation: EvaluationSummary | None
    status: Literal["pending", "running", "completed", "failed", "unsupported", "inconclusive"]
    current_stage: Literal["pending", "fetching", "generating_solutions", "generating_tests", "evaluating", "completed", "failed"]
    error: str | None
    warnings: Annotated[list[str], operator.add]
```

#### Key State Design Invariants:
1. **Reducers:** `warnings` uses `Annotated[list[str], operator.add]` so each node cleanly appends warnings without overwriting previous stages.
2. **Credential Isolation:** Neither API keys, tokens, nor internal secrets are stored in state. State serialization (`serialize_graph_state`) produces a sanitized, JSON-serializable dictionary.
3. **Domain Models:** Field values are validated Pydantic models from Phase 2–4 (`LeetCodeProblem`, `SolutionGenerationResult`, `TestGenerationResult`, `EvaluationSummary`).
4. **Distinction Between Operational Errors and Evaluation Failures:** A failed C++ example test is recorded as an `EvaluationSummary.overall_verdict = OFFICIAL_EXAMPLE_FAILED` with `status = "completed"`. Operational failures (e.g. LeetCode 404, Gemini network drops) record `error = "..."` with `status = "failed"`.

### Graph Nodes

1. **`fetch_problem` (`app/graph/nodes.py`)**:
   - Accepts `problem_id`. Invokes the cached LeetCode GraphQL client.
   - On success: updates `problem`, sets `current_stage="generating_solutions"`.
   - On error: records sanitized error message, marks `status="failed"`.
2. **`generate_solutions`**:
   - Calls the LangChain solution generator (`app.agents.solution_generator`).
   - Produces baseline (brute-force) and optimized C++17 candidates with complexity analysis.
   - On failure: captures error and routes to finalization.
3. **`generate_tests`**:
   - Invokes the test generator (`app.agents.test_generator`).
   - Extracts official example cases and infers the shared C++ test harness contract.
   - Attempts AI test generation via Gemini with bounded retries. On 429/503 exhaustion, preserves official examples and notes AI unavailability as a warning rather than failing fatally.
4. **`evaluate_candidates`**:
   - Calls the deterministic differential evaluator (`app.execution.evaluator`).
   - Compiles both C++ candidates using the shared harness and `g++`.
   - Executes official and AI cases under process limits, comparing results.
   - Produces structured `EvaluationSummary` with diagnostic logs.
5. **`finalize_result`**:
   - Reconciles overall workflow status (`completed`, `failed`, `unsupported`, `inconclusive`).
   - Preserves evaluation reports, warning lists, and error descriptions without fabricating success claims.

### Conditional Routing (`app/graph/routing.py`)

- **`route_after_fetch`**:
  - If `problem` is present: routes to `"generate_solutions"`.
  - If `problem` is missing or error set: routes to `"finalize_result"`.
- **`route_after_solutions`**:
  - If `solutions` contains valid candidates: routes to `"generate_tests"`.
  - If solution generation failed: routes to `"finalize_result"`.
- **`route_after_tests`**:
  - If test generation has usable cases AND harness is supported for execution: routes to `"evaluate_candidates"`.
  - If unsupported signature (e.g. `TreeNode*`) or no usable tests: routes directly to `"finalize_result"`.

### Checkpointing & Streaming

- **Checkpointing:** Optional in-memory checkpointing via `langgraph.checkpoint.memory.MemorySaver`. Thread IDs isolate state transitions per job ID. Checkpointing is non-durable and process-local.
- **Streaming:** The graph supports non-duplicative node update streaming via `workflow.stream(initial_state, stream_mode="updates")`, enabling terminal diagnostics and future web UI progress timelines without re-executing expensive LLM or compilation steps.
- **Dependency Injection:** `create_leetforge_workflow(dependencies=GraphDependencies(...))` allows 100% offline testing with mocked retrieval, LLM generators, and evaluation functions.

---

## Phase 6: LangGraph Reflection & Self-Correction

Phase 6 implements an autonomous, bounded self-repair cycle within the LangGraph state machine. When an algorithmic solution candidate fails during C++ evaluation, the system diagnoses the failure, invokes a LangChain reflection agent to generate a targeted patch, and re-evaluates the candidate using the shared test harness.

### Reflection & Self-Correction Architecture

```text
               ┌────────────────────────────────────────────────────────┐
               │                                                        │
               ▼                                                        │
       evaluate_candidates                                              │
               │                                                        │
               ▼                                                        │
         analyze_failure                                                │
               │                                                        │
         ┌─────┴───────────────┐                                        │
         │                     │                                        │
    repairable            no repair needed /                            │
     failure            budget exhausted / non-repairable               │
         │                     │                                        │
         ▼                     │                                        │
 reflect_and_repair            │                                        │
         │                     │                                        │
    ┌────┴────┐                │                                        │
    │         │                │                                        │
 valid     failed /            │                                        │
 repair   identical            │                                        │
    │         │                │                                        │
    └─────────┼────────────────┘                                        │
              │  (Re-evaluate repaired candidate)                       │
              └─────────────────────────────────────────────────────────┘
                                       │
                                       ▼
                                 finalize_result
                                       │
                                       ▼
                                      END
```

### Core Components

1. **Failure Diagnosis (`app/agents/failure_analyzer.py`)**:
   - Inspects `EvaluationSummary` and classifies root failure into `FailureType`:
     - `COMPILATION_ERROR`: G++ syntax or linkage error.
     - `RUNTIME_ERROR`: Segmentation fault, assertion abort, out-of-bounds access.
     - `TIMEOUT`: Execution exceeded per-process timeout (infinite loop or O(2^n)).
     - `OFFICIAL_EXAMPLE_MISMATCH`: Wrong answer on ground-truth LeetCode example.
     - `DIFFERENTIAL_MISMATCH`: Baseline and optimized outputs diverge on AI stress test.
     - `UNSUPPORTED`: Non-executable harness signature (not repairable via reflection).
     - `NONE`: All tests passed.
   - Selects target candidate (`optimized` prioritized over `brute_force`).
   - Extracts specific compiler diagnostics, inputs, and actual vs. expected outputs.

2. **Reflection Agent (`app/agents/reflector.py`)**:
   - Uses LangChain structured output (`ReflectionResult`) backed by Google Gemini.
   - Receives problem description, starter code, current code, failing test diagnostics, and prior attempt summaries.
   - Produces `root_cause_analysis`, `proposed_fix`, `confidence` rating, and valid, self-contained C++17 `corrected_code` adhering to the official class/method signature.
   - Enforces Pydantic code validators: strips markdown fences, verifies `class Solution`, and strictly forbids standalone `main()` declarations.

3. **Graph Nodes & Routing (`app/graph/nodes.py`, `app/graph/routing.py`)**:
   - **`analyze_failure`**: Analyzes the latest evaluation summary, enforces the repair budget (`MAX_REPAIR_ATTEMPTS = 3`), checks for unrepairable or passing conditions, and sets `repair_status`.
   - **`reflect_and_repair`**: Invokes the reflection agent. Rejects repairs with identical code to prevent infinite cycles. Records structured `RepairAttempt` history into `repair_history`.
   - **Re-evaluation Cycle in `evaluate_candidates`**:
     - Retains the fixed test suite generated in Phase 3 (never re-synthesizes tests during repair).
     - Tracks best candidate performance (`best_solution_code`, `best_evaluation`).
     - **Rollback on Regression**: If a repair attempts results in fewer passed tests or introduces compilation failure, the system restores the previous best candidate and halts the loop.

4. **Safety & Budget Invariants**:
   - Hard budget constraint: Defaults to `MAX_REPAIR_ATTEMPTS = 3` (configurable via `GraphDependencies` or `.env`).
   - Recursion limits: LangGraph `recursion_limit` safely bounds cycle depth (`2 * max_repairs + 10`).
   - Clean skip: Passing solutions bypass reflection entirely.

### Verification & Testing

- **Backend Test Suite:** **169 tests passed** with 0 failures and 0 warnings (`backend/tests/`).
- **Deterministic Repair Verification:** `test_reflection_integration.py` verifies with real `g++` compilation that a flawed candidate (0/3 passed) is repaired to 3/3 passed.
- **Diagnostic Scripts:**
  ```powershell
  # Standard live workflow diagnostic (Problem 1, skips reflection on success)
  .\backend\.venv\Scripts\python.exe backend/scripts/test_reflection.py 1

  # Force bug injection (triggers self-repair loop and demonstrates candidate healing)
  .\backend\.venv\Scripts\python.exe backend/scripts/test_reflection.py 1 --force-bug
  ```

---

## Phase 7: REST API, Server-Sent Events & API Contracts

Phase 7 introduces the complete FastAPI HTTP interface and real-time event streaming layer, serving as the bridge between the backend LangGraph engine and future client interfaces.

### Endpoints Implemented

| Method | Endpoint | Description | Status Code |
|---|---|---|---|
| `GET` | `/health` | Root health check | 200 OK |
| `GET` | `/api/v1/health` | Versioned API health check | 200 OK |
| `GET` | `/api/v1/problems/{problem_id}` | Normalized LeetCode problem metadata | 200 OK / 400 / 404 |
| `POST` | `/api/v1/solves` | Asynchronously initiate a problem solve pipeline | 202 Accepted |
| `GET` | `/api/v1/solves/{job_id}` | Poll solve job state and final results | 200 OK / 404 Not Found |
| `GET` | `/api/v1/solves/{job_id}/events` | Server-Sent Events (SSE) real-time streaming | 200 OK (text/event-stream) |

### Architecture Highlights

1. **Thread-Safe In-Memory `JobManager` (`app/api/jobs.py`)**:
   - Manages asynchronous job lifecycle independently of client HTTP request lifecycles.
   - Executes `workflow.stream(...)` within dedicated background daemon threads, preventing asyncio event loop closure conflicts.
   - Preserves complete, ordered history of `StageEvent` records for late-joining clients or reconnections.
   - Emits structured events matching `text/event-stream` RFC specification (`data: {...}\n\n`).
   - Handles client disconnects (`GeneratorExit`, `asyncio.CancelledError`) cleanly without process disruption.

2. **Strict Pydantic Schemas (`app/api/schemas.py`)**:
   - `SolveJobCreateRequest`: Input validation (`problem_id: int >= 1`, `max_repairs: int = 0..3`).
   - `SolveJobCreateResponse`: Returns `job_id`, `status: "pending"`, and `created_at`.
   - `StageEvent`: Structured event schema containing `event`, `stage`, `message`, `data`, and `timestamp`.
   - `SolveJobStatusResponse`: Comprehensive payload returning normalized problem metadata, generated solutions, test suites, evaluation summaries, repair attempt histories, warnings, and error messages.

3. **Security Gates & Execution Safety (`app/config.py`, `app/api/v1/solves.py`)**:
   - **Disabled by Default:** Local C++ compilation and execution is disabled by default (`ENABLE_CODE_EXECUTION=false`). Calls to `POST /api/v1/solves` return HTTP 403 Forbidden with actionable remediation.
   - **Localhost Binding:** Local development servers must bind to `127.0.0.1` (`--host 127.0.0.1`), never `0.0.0.0`.
   - **Public Deployment Prohibition:** Public deployment is strictly prohibited without a hardened containerized sandbox (Docker/gVisor/nsjail). Subprocess timeouts do not constitute a secure execution sandbox.
   - **Zero Diagnostic Leakage:** No diagnostic reference solutions or mock solutions are silently substituted into production API responses; failures are accurately surfaced.
   - **Credential Protection:** API keys and credentials are never emitted in API responses, logs, or traces.

4. **Concurrency Bounds & Resource Protection**:
   - **Concurrency Limit:** Bounded concurrent workflows (`MAX_CONCURRENT_JOBS`, default 2). Excess requests receive structured HTTP 429 Too Many Requests responses.
   - **Guaranteed Capacity Release:** Active worker IDs are tracked under threading locks and guaranteed to release in `finally` blocks upon job completion or failure.
   - **Duplicate Execution Prevention:** Jobs verify `pending` status before execution, preventing redundant worker threads.
   - **Bounded Memory:** Events per job are capped at `MAX_EVENTS_PER_JOB` (default 100), and completed jobs are pruned when exceeding `MAX_JOBS_HISTORY` (default 50).
   - **In-Memory Limitations:** In-memory job state is ephemeral, single-instance only, and resets on process restart.

5. **Authoritative Repair Budget Validation**:
   - Default: 3 attempts. Range: 0 to 3 attempts.
   - Setting `max_repairs=0` cleanly disables the reflection loop (`repair_status="disabled"`).
   - Backend configuration (`MAX_REPAIR_BUDGET`) authoritatively bounds incoming requests; requests exceeding server budget return HTTP 400.

6. **CORS Middleware Support (`app/main.py`)**:
   - Configured with `CORSMiddleware` to allow local cross-origin development (`http://localhost:5173`, `http://localhost:3000`).

### Verification & Testing

- **Automated Test Suite:** **200 passing backend tests** (`pytest backend/tests -v`).
- **Running the Development Server:**
  ```powershell
  # Launch FastAPI backend bound strictly to 127.0.0.1
  .\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --reload
  ```
- **Interactive Developer Diagnostic:**
  ```powershell
  # Run live API diagnostic (health, problem metadata, async solve submission, SSE streaming, status polling)
  .\backend\.venv\Scripts\python.exe backend/scripts/test_api.py 1
  ```

---

## Phase 8: Frontend Developer Workspace

LeetForge features a modern, responsive, dark-first developer workspace combining problem discovery, read-only Monaco Editor C++17 inspection, live LangGraph workflow timelines, and execution/reflection evidence.

### Frontend Features
* **Problem Discovery:** Lookup by numeric problem ID with instant validation, featured problem cards (#1, #2, #20, #21, #53, #70), and live API connectivity pill.
* **Problem Statement Viewer:** Sanitized description rendering, difficulty badges, topic chips, structured examples, constraints, and official starter code templates.
* **C++17 Solution Workspace:** Tabbed views for Optimized, Brute Force (Baseline), and Side-by-Side comparison using read-only Monaco Editor. Line numbers, clipboard copy, and word-wrap toggle.
* **LangGraph Workflow Timeline:** Real-time stage progression (`fetch_problem` → `generate_solutions` → `generate_tests` → `evaluate_candidates` → `analyze_failure` → `reflect_and_repair` → `finalize_result`) with live SSE streaming event logs and reflection loop cycle markers.
* **Truth in Labeling for Workflow Stages:**
  - **Completed Stages (Emerald Check):** Displayed only when the stage genuinely produced its output artifact or emitted `stage_completed`.
  - **Failed Stages (Rose X):** Clearly marked with a red failed indicator and identified stage name (e.g. `(Failed at: generate_solutions)`).
  - **Skipped Stages (Slate Dash):** Downstream un-executed stages (e.g. `generate_tests`, `evaluate_candidates`) are displayed as `skipped` rather than falsely showing completed.
  - **Sanitized Quota Diagnostics:** Replaces internal raw exception tracebacks with user-friendly messages: *"Gemini API quota exceeded. Solution generation is temporarily unavailable. Please check your quota or try again after it resets."* accompanied by an explicit `GEMINI_QUOTA_EXCEEDED` error category badge.
* **Non-Retry on Daily Quota Exhaustion:** Provider rate-limits and daily quotas are classified; daily quota exhaustion aborts retries immediately without burning additional requests.
* **Test Results Dashboard:** Official example pass rates, differential agreement checks, compilation error output, and per-case outcome table.
* **Truth in Labeling:** Explicit disclosures stating that passing official examples does not guarantee correctness on unseen inputs.
* **Reflection History:** Detailed view of each repair iteration, root-cause diagnosis, and side-by-side code revision diffs.
* **Safety & Quota Alerts:** Clear handling for disabled code execution (HTTP 403) and Gemini API/concurrency limits (HTTP 429).

### Running the Frontend Locally

```powershell
# 1. Navigate to frontend directory
cd frontend

# 2. Install dependencies
npm install

# 3. Run development server (proxies /api to http://127.0.0.1:8000)
npm run dev

# 4. Run automated tests (49 tests)
npm test

# 5. Build production bundle
npm run build
```

---

## Production Execution & Isolated Sandboxing (Judge0 Integration)

LeetForge provides production-grade, secure C++17 evaluation by decoupling solution generation from code execution and integrating an external, isolated Judge0 execution backend.

### Execution Backend Modes

| Backend Mode (`EXECUTION_BACKEND`) | Description | Suitable Environment | Local Execution Flag (`ENABLE_CODE_EXECUTION`) |
|---|---|---|:---:|
| `none` (default) | Pure AI generation mode. Solutions are generated and presented; execution is skipped and reported as `NOT_PERFORMED`. | Public deployments without sandbox | `false` |
| `judge0` | Remote isolated sandbox mode. Compiles and executes C++17 harnesses inside an external Judge0 instance. Official examples, differential agreement, and compilation diagnostics report real results. | Production (Render, AWS, GCP, etc.) | `false` (enforced) |
| `local` | Host subprocess execution using local `g++`. Only permitted in trusted developer environments. | Local development only | `true` (required) |

### Why Subprocess Execution Is Disabled in Production

Raw subprocess compilation and execution (`g++`, `exec`) on public shared infrastructure (such as Render Web Services) is an unsafe security vector:
- Malicious or LLM-hallucinated C++ code could attempt filesystem tampering, process enumeration, network probes, or resource exhaustion (fork bombs / memory exhaustion).
- Setting `ENABLE_CODE_EXECUTION=false` in Render environment variables guarantees the host process will never spawn raw compiler or binary subprocesses.
- When `EXECUTION_BACKEND=judge0`, all C++ compilation and execution occurs inside the remote, sandboxed Judge0 worker environment with strict kernel-level sandboxing (cgroups, namespaces, rlimits).

### Judge0 Evaluation Pipeline

1. **Harness Generation:** The backend synthesizes a deterministic C++17 test harness embedding the candidate class, STL serialization helpers, and typed input/output runners.
2. **Compilation Phase:** The harness is submitted to Judge0. If compilation fails, detailed compiler diagnostics are captured and mapped directly to the candidate's report, and subsequent execution is halted.
3. **Official Example Verification:** Official examples extracted from LeetCode problem descriptions are executed. Outputs are parsed and verified using exact matching, order-insensitive multiset comparison, or relative/absolute floating-point tolerances ($10^{-5}$).
4. **Differential Stress Testing:** When execution is enabled, the LangGraph test synthesis agent generates 8 bounded AI stress test cases. The baseline (brute-force) and optimized candidates are executed against these cases, comparing their outputs differentially.
5. **Verdict Prioritization:** Execution verdicts follow a strict severity hierarchy:
   $$\text{TIMEOUT} \longrightarrow \text{RUNTIME\_ERROR} \longrightarrow \text{OFFICIAL\_EXAMPLE\_FAILED} \longrightarrow \text{DIFFERENTIAL\_MISMATCH} \longrightarrow \text{OFFICIAL\_EXAMPLES\_PASSED}$$
6. **Provenance & Truth in Labeling:** AI-generated stress test cases are explicitly labeled with `PROVENANCE: AI_SYNTHETIC` to disclose that they lack authoritative reference answers.

### Configuring Judge0 for Production (Render)

To enable live C++ evaluation on Render, set the following environment variables in the Render Dashboard (**Environment** tab of your Web Service):

```bash
# 1. Keep local subprocess execution strictly disabled
ENABLE_CODE_EXECUTION=false

# 2. Select Judge0 as the active execution backend
EXECUTION_BACKEND=judge0

# 3. Provider Configuration (RapidAPI Judge0 CE example)
JUDGE0_API_URL=https://judge0-ce.p.rapidapi.com
JUDGE0_API_KEY=your_rapidapi_key_here
JUDGE0_API_HOST=judge0-ce.p.rapidapi.com

# 4. Compiler & Sandbox Limits
JUDGE0_CPP_LANGUAGE_ID=54
JUDGE0_CPU_TIME_LIMIT=2.0
JUDGE0_WALL_TIME_LIMIT=5.0
JUDGE0_MEMORY_LIMIT_KB=256000
JUDGE0_MAX_OUTPUT_BYTES=262144
JUDGE0_SUBMISSION_TIMEOUT=30.0
JUDGE0_MAX_CONCURRENT_SUBMISSIONS=4
```

### Self-Hosted Judge0 CE Setup (Alternative)

If using a self-hosted Judge0 CE instance via Docker:

```bash
# Clone Judge0 repository
git clone https://github.com/judge0/judge0.git
cd judge0

# Start Judge0 CE with Docker Compose
docker compose up -d db redis
sleep 10
docker compose up -d
```

Then configure LeetForge:
```bash
EXECUTION_BACKEND=judge0
JUDGE0_API_URL=http://<your-server-ip>:2358
# JUDGE0_API_KEY is not required for standard open self-hosted instances
ENABLE_CODE_EXECUTION=false
```



