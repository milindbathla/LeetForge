# LeetForge — Product Plan, Architecture & Workflow

> **Project:** LeetForge  
> **Working directory / repository:** `LeetForge/`  
> **Document:** `plan.md` (place at the repository root)  
> **Status:** Proposed architecture — not yet implemented  
> **Version:** 0.1 · 26 October 2026  
> **Development environment:** Google Antigravity, Git, GitHub  
> **Primary goal:** Build a polished full-stack **agentic AI algorithm solver** using **LangChain + LangGraph**, with transparent testing and iterative correction.

---

## 1. Product Vision

**LeetForge** is a web application that takes a LeetCode problem number, retrieves the problem, generates a clear brute-force solution and an optimized C++17 solution, tests them, attempts to repair failures, and explains the result.

**Tagline:** *Forge. Test. Refine.*

### Who it is for

- Students learning data structures and algorithms.
- Developers comparing brute-force and optimized strategies.
- Users interested in seeing how a multi-step AI coding workflow reaches an answer.

### Core user experience

1. Enter a LeetCode problem number, e.g. `1`.
2. Review the fetched problem statement and constraints.
3. Click **Solve** and watch a live timeline of agent stages.
4. View the brute-force and optimized C++17 solutions.
5. Inspect time/space complexity, test results, and any repair attempts.
6. Copy the final code for manual use on LeetCode.

**Principle:** Show the evidence behind a result; never represent locally generated-test agreement as an official LeetCode acceptance verdict.

---

## 2. Scope & Product Requirements

### MVP (required)

- [ ] Problem lookup by numeric LeetCode ID.
- [ ] Display title, difficulty, statement, examples, constraints when available, and original problem link.
- [ ] Generate **brute-force** and **optimized** C++17 solutions with explanations and complexity claims.
- [ ] Use LangChain prompt templates and Pydantic-validated structured model outputs.
- [ ] Use LangGraph `StateGraph` with explicit nodes, conditional edges, shared state, and a bounded repair cycle.
- [ ] Generate valid test inputs, including boundary cases, and use examples as test evidence where possible.
- [ ] Compile and execute code through an isolated execution component.
- [ ] Show compiler errors, runtime errors, mismatches, tests executed, and repair history.
- [ ] Offer a usable responsive frontend with copyable C++ code and understandable statuses.
- [ ] Handle unavailable LeetCode metadata, bad IDs, malformed LLM output, API limits, and timeouts.
- [ ] Add automated tests for core components and the full graph using mocks.

### Post-MVP (deliberately deferred)

- [ ] User accounts and solve history.
- [ ] Python/Java/other solution languages.
- [ ] Visual algorithm traces and complexity charts.
- [ ] User-provided/custom test cases and step-through debugging.
- [ ] Optional user approval before accepting a repaired solution.
- [ ] Benchmarking and performance comparisons.
- [ ] Multiple model providers / model selection.
- [ ] Persistent background worker queue for scalable production traffic.
- [ ] Direct submissions to LeetCode **only if** explicitly approved later and consistent with applicable rules.

### Explicitly out of scope for MVP

- Automatically logging in to LeetCode or submitting on the user's behalf.
- Claiming access to or success on LeetCode hidden tests.
- Supporting every possible C++ problem signature on day one; start with a documented, tested subset and expand incrementally.
- Executing untrusted generated C++ directly on a public web server without isolation.

---

## 3. Technology Decisions

| Layer | Technology | Why / role |
|---|---|---|
| Development | Google Antigravity | Coding, refactoring, test runs, reviews |
| Version control | Git + GitHub | Changes tracked phase by phase |
| Frontend | React + TypeScript + Vite | Responsive, typed browser UI |
| Styling | Tailwind CSS (proposed) | Consistent reusable UI components |
| Backend | Python 3.12+ + FastAPI | Typed HTTP API, streaming events |
| Agent orchestration | **LangGraph** | `StateGraph`, state, conditional routing, retry loop, checkpointing |
| LLM application layer | **LangChain** | Gemini adapter, prompt templates, structured outputs |
| Model | Google Gemini (configurable model ID) | Solution, test, harness, and repair generation |
| Schema validation | Pydantic | API DTOs and LLM outputs |
| Problem source | LeetCode public endpoints | Metadata and statement retrieval; endpoint stability is not guaranteed |
| Target code | C++17 | Baseline problem-solving language |
| Compiler | `g++ -std=c++17` | Compile generated solution and harness |
| Execution | Isolated runner / sandbox | Resource-limited untrusted code execution |
| Local testing | pytest + frontend test tools | Deterministic tests and contract checks |
| Local checkpointing | LangGraph in-memory initially; SQLite later | Resume/debug state for development |
| Production state (later) | Persistent DB + workers | Recover jobs and scale concurrent solves |

**LLM integration choice:** Prefer `langchain-google-genai` and its `ChatGoogleGenerativeAI` interface. Use `with_structured_output(PydanticModel)` rather than extracting JSON with fragile regexes. Keep `GEMINI_MODEL` configurable: verify the model ID and access at setup time instead of hardcoding a model name from the previous project.

**Framework division:** LangChain handles prompting, model IO, and schemas. LangGraph controls workflow transitions. Problem fetching, C++ compilation, execution, and most validation should be **deterministic tools/services**, not additional LLM agents.

---

## 4. High-Level System Architecture

```mermaid
flowchart LR
    U[User / Browser] --> UI[React + TypeScript UI]
    UI -->|REST + job events| API[FastAPI]
    API --> GRAPH[LangGraph Solver Workflow]

    GRAPH --> LC[LeetCode Client]
    LC --> LCA[(LeetCode APIs)]

    GRAPH --> PROMPTS[LangChain Chains + Pydantic]
    PROMPTS --> GEMINI[(Google Gemini)]

    GRAPH --> RUNNER[Isolated C++17 Runner]
    RUNNER --> COMPILER[g++ + executable]

    GRAPH --> CP[(Graph Checkpoints)]
    API --> STORE[(Job / Result Store)]
    GRAPH --> STORE
```

### Layer boundaries

- **Frontend:** Displays problems, progress, code, and verification results. Never contains the Gemini API key.
- **FastAPI:** Validates requests, creates/reads solve jobs, streams sanitized progress, maps failures to user-facing statuses.
- **LangGraph:** Owns the end-to-end solve lifecycle and bounded self-correction cycle.
- **LangChain + Gemini:** Generate candidate solutions, tests, adapter/harness specification, and repair suggestions.
- **LeetCode client:** Retrieves and normalizes public problem content without tying graph nodes to one endpoint's raw response format.
- **Execution service:** Compiles code once per candidate where possible, runs tests with limits, and returns typed diagnostics.
- **Validation service:** Compares outputs *semantically* when possible and records the strength of evidence.

---

## 5. LangGraph Workflow (Source of Truth)

```mermaid
flowchart TD
    START([START]) --> FETCH[fetch_problem]
    FETCH -->|Problem unavailable| FAILED[finalize_failure]
    FETCH -->|Problem ready| GENERATE[generate_solutions]
    GENERATE -->|Generation error| FAILED
    GENERATE --> TESTS[prepare_tests]
    TESTS --> HARNESS[prepare_shared_harness]
    HARNESS -->|Unsupported signature / invalid harness| UNCERTAIN[finalize_unverified]
    HARNESS --> EXECUTE[run_candidates]
    EXECUTE --> EVAL[evaluate_results]

    EVAL -->|Evidence sufficient + all pass| DONE[finalize_result]
    EVAL -->|Fixable failure + attempts remain| REFLECT[reflect_and_repair]
    EVAL -->|Oracle invalid / ambiguous / attempts exhausted| UNCERTAIN
    EVAL -->|Non-recoverable infrastructure failure| FAILED

    REFLECT -->|Patched optimized code| EXECUTE
    REFLECT -->|Cannot repair| UNCERTAIN

    DONE --> END([END])
    UNCERTAIN --> END
    FAILED --> END
```

### Node responsibilities

| Node | Work performed | Output |
|---|---|---|
| `fetch_problem` | Resolve ID, fetch raw content, normalize fields | `Problem` |
| `generate_solutions` | LangChain generates brute-force and optimized C++17 candidates | `SolutionPair` |
| `prepare_tests` | Parse usable examples, generate edge cases, validate test input shape | `TestCase[]` |
| `prepare_shared_harness` | Build **one consistent input/output adapter** for the problem signature; validate it | `HarnessSpec` |
| `run_candidates` | Compile and execute both solutions using the same test protocol | `ExecutionBatch` |
| `evaluate_results` | Compare outputs / expected assertions and classify failure | `Evaluation` |
| `reflect_and_repair` | Explain failing evidence and propose one bounded correction | Updated candidate + `ReflectionRecord` |
| `finalize_result` | Return solutions, claims, and supported verification level | `SolveResult` |
| `finalize_unverified` | Return best available code with limitations and diagnostics | `SolveResult` |
| `finalize_failure` | Return structured error without falsely reporting success | `SolveResult` |

### Routing & retry rules

1. Allow at most **3 repair attempts** by default, configurable with `MAX_REPAIR_ATTEMPTS`.
2. Retry only when an error is plausibly fixable (e.g. optimized compile failure, runtime error, mismatch).
3. **Never assume the brute-force candidate is correct.** If it crashes, disagrees with an available expected result, or is too slow, mark the oracle unreliable; do not award a pass.
4. Generate a **shared** harness/serializer for both algorithms. Do not let the model invent two incompatible `main()` implementations.
5. Do not infinitely re-generate tests or harnesses on each correction. Keep a stable regression test set across attempts.
6. Preserve failed input, observed output, diagnostics, attempted fix, and attempt number in state.
7. Distinguish expected multi-answer solutions (e.g. alternative valid index pairs) from genuine failure using problem-aware validators when supported.
8. If the evaluator cannot establish correctness, return **unverified**, not **verified**.

---

## 6. Shared Graph State & Data Contracts

Use `TypedDict` (or an equivalent supported typed state schema) for LangGraph state, and Pydantic models for external / LLM boundaries.

### Proposed `SolverState`

```python
class SolverState(TypedDict, total=False):
    job_id: str
    problem_id: int
    problem: dict                  # normalized Problem model, serialized
    brute_solution: dict          # validated GeneratedSolution
    optimized_solution: dict      # validated GeneratedSolution
    tests: list[dict]             # validated TestCase objects
    harness: dict                 # shared HarnessSpec
    execution: dict               # latest ExecutionBatch
    evaluation: dict              # latest Evaluation
    repair_count: int
    reflection_history: list[dict]
    stage: str
    status: str                   # running | completed | unverified | failed
    error: str | None
```

**Implementation note:** The above is an architectural sketch, not copy-paste-ready production code. Keep the actual schema explicit and versioned; use supported LangGraph reducers where multiple branches append to the same field. Avoid placing API keys and other secrets in graph state or checkpoints.

### Core Pydantic contracts

- **`Problem`**: `number`, `slug`, `title`, `difficulty`, `description`, `examples`, `constraints`, `starter_code_cpp`, `source_url`.
- **`GeneratedSolution`**: `approach` (`brute` / `optimized`), `code`, `explanation`, `time_complexity`, `space_complexity`, `method_signature`.
- **`TestCase`**: `id`, `origin` (`example` / `generated` / `regression`), `input_data`, `expected_output` (optional), `description`, `validation_mode`.
- **`HarnessSpec`**: shared input decoder, method invocation / serialization protocol, compile wrapper, supported return-value handling.
- **`RunResult`**: candidate, case ID, status, stdout/stderr, exit code, compile diagnostics, wall time, timeout flag.
- **`Evaluation`**: `status`, pass/fail/unknown counts, failures, oracle reliability, evidence level, next action.
- **`ReflectionRecord`**: attempt index, failed case, diagnosis, original version reference, proposed fix, retest outcome.
- **`SolveResult`**: problem, solution pair, final status, evidence summary, test counts, repair history, user-facing warnings.

### Verification labels shown to users

- `SAMPLE_TESTS_PASSED` — passed usable examples with known expected behavior.
- `DIFFERENTIAL_TESTS_PASSED` — candidates agreed on local tests; **not** proof of correctness.
- `VALIDATED_BY_ORACLE` — compared against a trusted, independent validator/reference for supported cases.
- `PARTIALLY_VERIFIED` — insufficient test coverage or limited validator support.
- `UNVERIFIED` — cannot establish a trustworthy local result.
- `FAILED` — generation, compilation, runtime, or workflow failure.

Do **not** display “Accepted on LeetCode” unless an actual authorized LeetCode submission produced that verdict (outside MVP).

---

## 7. End-to-End User & Data Workflow

### Happy path

1. **Input:** User enters problem ID `1` and clicks **Solve**.
2. **API:** `POST /api/v1/solves` validates the ID and creates a `job_id`.
3. **Fetch:** LeetCode client resolves the slug and retrieves statement / starter code.
4. **Generate:** LangChain prompts Gemini for two C++17 solutions in structured form.
5. **Tests:** Gather official examples when usable, add generated boundary tests, reject malformed inputs.
6. **Harness:** Build one tested adapter for the method signature and input/output format.
7. **Execute:** Compile each candidate in isolation, then execute the same test cases against both.
8. **Evaluate:** Check independently known expectations first; compare brute and optimized behavior where appropriate; record ambiguity.
9. **Repair if needed:** Reflection node receives evidence, patches the optimized candidate, and re-runs the same suite (maximum 3 attempts).
10. **Finalize:** Store a result with precise verification level and send progress/result to the frontend.
11. **UI:** Display problem, approaches, C++ code, complexity, passed/failed/unknown tests, and repair trace.

### Error paths

| Situation | Required behavior |
|---|---|
| Invalid problem ID | Return validation error; do not start graph |
| LeetCode endpoint blocked or changed | Show retrieval error; log safe diagnostics; allow manual problem entry later |
| Gemini key / quota / transient API failure | Distinguish configuration, throttling, transient failures; limited retries with backoff |
| Non-conforming structured LLM output | Validate; retry a bounded number of times or return a generation error |
| Unsupported C++ signature or custom class | Mark unsupported/unverified, not success |
| Compiler failure | Return diagnostics; send optimized failure to reflection when appropriate |
| Runtime timeout or resource breach | Kill runner; record case; do not silently retry forever |
| Brute-force candidate incorrect | Reject it as ground truth and label evidence insufficient |
| Correct outputs have multiple representations | Use semantic validator where supported; otherwise mark ambiguous |
| Repair limit reached | Return the last candidate plus failure and history, marked unverified/failed |

---

## 8. Backend API (Planned)

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/v1/health` | Basic health information |
| `GET` | `/api/v1/problems/{problem_id}` | Fetch and normalize problem metadata |
| `POST` | `/api/v1/solves` | Start a solve; returns `job_id` and `status` |
| `GET` | `/api/v1/solves/{job_id}` | Current status / final result |
| `GET` | `/api/v1/solves/{job_id}/events` | Server-Sent Events (SSE) for workflow stage changes |

**MVP implementation:** In-process jobs and in-memory state are acceptable for **single-process local development**. They are not restart-safe or suitable for multi-worker production. Use graph checkpointing for workflow state and add durable job storage / workers before scaling or deploying publicly.

### Event format (illustrative)

```json
{
  "job_id": "example-id",
  "stage": "run_candidates",
  "event": "stage_completed",
  "message": "Finished compiling and running generated candidates",
  "timestamp": "ISO-8601 timestamp"
}
```

Never stream credentials, private environment variables, arbitrary raw prompt secrets, or unsafe internal execution details to the browser.

---

## 9. Frontend Product Design

### Pages / panels (MVP)

- **Landing / Solver:** Product branding, problem ID input, Solve button, validation errors.
- **Problem details:** Title, difficulty, description, examples, source link.
- **Workflow timeline:** Fetch → Generate → Prepare Tests → Execute → Evaluate → Reflect (if needed) → Finalize.
- **Solutions:** Brute force and optimized code tabs, syntax highlighting, copy code, explanations, complexities.
- **Verification:** Status badge, tested-case counts, which checks were trusted, failure details.
- **Reflection history:** Attempt number, failure category, diagnosis summary, outcome.

### UX requirements

- Visible loading/progress states and accessible error messages.
- Mobile-responsive layout; keyboard-operable tabs/buttons.
- Preserve the displayed result while users switch solution tabs.
- Don't suggest LeetCode “Accepted” on the basis of local tests.
- Use skeleton states and a clear empty state before a solve.
- Copy **only the requested C++ `Solution` code**, not the generated local harness.

---

## 10. Proposed Repository Structure

```text
LeetForge/
├── plan.md                       # This living source-of-truth plan
├── README.md                     # User-facing setup, screenshots, features
├── .gitignore
├── .env.example                  # Names only; never commit secrets
├── backend/
│   ├── pyproject.toml            # Dependencies and tools
│   ├── app/
│   │   ├── main.py               # FastAPI app setup
│   │   ├── api/
│   │   │   ├── routes_problems.py
│   │   │   ├── routes_solves.py
│   │   │   └── schemas.py
│   │   ├── config.py
│   │   ├── models/                 # Problem, solution, test, result contracts
│   │   ├── leetcode/
│   │   │   ├── client.py          # HTTP calls + error handling
│   │   │   └── normalizer.py
│   │   ├── llm/
│   │   │   ├── client.py          # ChatGoogleGenerativeAI initialization
│   │   │   ├── prompts.py         # ChatPromptTemplate definitions
│   │   │   └── schemas.py
│   │   ├── graph/
│   │   │   ├── state.py
│   │   │   ├── nodes.py
│   │   │   ├── routing.py
│   │   │   └── builder.py         # StateGraph wiring / checkpointer
│   │   ├── services/
│   │   │   ├── generator.py       # Solution generation
│   │   │   ├── tests.py           # Test creation / normalization
│   │   │   ├── harness.py         # Shared C++ adapter
│   │   │   ├── evaluator.py       # Assertions / differential checks
│   │   │   ├── reflection.py      # Failure-driven patch generation
│   │   │   └── jobs.py            # Local job lifecycle, later replaceable
│   │   └── execution/
│   │       ├── interface.py       # Typed runner contract
│   │       ├── sandbox_runner.py  # Isolated compiler / executor
│   │       └── limits.py          # Time/memory/process settings
│   └── tests/
│       ├── unit/
│       ├── integration/
│       ├── graph/
│       └── fixtures/
├── frontend/
│   ├── package.json
│   ├── src/
│   │   ├── pages/
│   │   ├── components/
│   │   ├── api/
│   │   ├── hooks/
│   │   ├── types/
│   │   └── styles/
│   └── public/
├── docs/
│   ├── architecture/             # Optional detailed diagrams / ADRs
│   └── testing/                  # Test strategy and fixture specs
└── .github/workflows/           # CI after local foundations work
```

**Avoid empty scaffolding:** Only create directories/files when their phase starts. Maintain this tree as the intended end state, not a demand to generate dozens of placeholders on day one.

---

## 11. Reliability, Security & Correctness Rules

### Correctness

1. Passing synthetic tests is **evidence**, not a correctness proof.
2. Parse and validate known examples independently when possible.
3. Compare candidates using a shared test protocol; canonical stdout equality alone may be wrong for problems with multiple valid outputs.
4. Track unsupported signatures, nondeterministic behavior, ambiguous expected outputs, and unreliable oracle results.
5. Test the evaluator itself on deliberate wrong solutions and special cases.
6. Preserve all failed test inputs for reproducible regression tests.
7. Avoid re-running the full LLM pipeline when one deterministic stage can be retried separately.

### Security

- Treat fetched problem text and LLM-generated source as **untrusted input**.
- Compile/run C++ only in an isolated environment with no network access, restricted filesystem, CPU/wall-time/memory/process limits, non-root execution, and controlled temporary directories.
- Never assume Python `subprocess` or a timeout alone is a secure sandbox.
- For local early development, an explicitly gated **trusted developer mode** may be used for experiments; it must be off for public deployment.
- Validate API input size, use server-side API keys, enforce CORS appropriately, and redact credentials from logs/traces.
- Add basic rate limiting and job limits before making the service public.
- Do not allow problem content to override system instructions or tool policies through prompt injection.
- Confirm applicable LeetCode usage conditions and avoid unauthorized automated submission.

### Performance & costs

- Cache stable problem metadata where appropriate, respecting upstream policies.
- Compile a candidate once per test suite when possible; avoid recompiling per test case.
- Set limits on LLM calls, repair attempts, token use, test count, and execution duration.
- Store structured metrics: per-stage latency, token use where available, compile failures, pass rates, repair counts.
- Make model access optional in unit tests through dependency injection and mocks.

---

## 12. Development Phases & Acceptance Gates

Each phase follows **Plan → Implement → Run tests → Review → Update this file → Commit**. Do not start the next phase until the current acceptance gate passes.

### Phase 0 — Repository & toolchain

- [ ] Open the cloned `LeetForge` GitHub repository in Antigravity.
- [ ] Add `plan.md`, `.gitignore`, `.env.example`, initial README.
- [ ] Confirm Python, Node/npm, Git, and compiler/tooling availability.
- [ ] Set up Python virtual environment and frontend package workspace.
- [ ] Add minimal formatting/lint/test commands.

**Gate:** Clean repo structure; reproducible setup; no tracked secrets; initial commit.

### Phase 1 — Backend foundation + LangChain model connection

- [x] FastAPI health route and central config.
- [x] Install compatible LangChain, LangGraph, and Gemini packages.
- [x] Implement model adapter with configurable model name and secret via environment.
- [x] Demonstrate a typed Pydantic structured-output call in a small diagnostic script.
- [x] Unit tests do not call paid/external LLM services.

**Gate:** Health endpoint and mocked structured-output tests pass; optional live Gemini smoke test succeeds when credentials are configured.

### Phase 2 — LeetCode ingestion

- [x] Fetch problem by numeric ID.
- [x] Normalize metadata, HTML statement, examples, starter signature.
- [x] Add timeouts, errors, fixtures, and tests for invalid/missing problems.
- [x] Define supported problem signature subset for MVP.

**Gate:** Representative problem metadata verified against known fixtures and a live smoke test, when available.

### Phase 3 — LangChain solution and test generation

- [x] Prompt templates and Pydantic schemas for brute/optimized candidates.
- [x] Structured outputs with validation and retry policy.
- [x] Deterministic preprocessing of usable examples.
- [x] Test-case generation constrained by input schema.
- [x] Shared harness generation / adapter design.

**Gate:** A representative supported problem yields syntactically valid structured candidates, test cases, and one coherent harness protocol.


### Phase 4 — Code execution and evaluation

- [x] Implement `Runner` interface and the isolated C++17 runner.
- [x] Compile and execute controlled fixtures; capture failures and resource use.
- [x] Run the same protocol against brute and optimized candidates.
- [x] Evaluate known expectations and differential tests with evidence labels.
- [x] Add negative tests for wrong answers, compile errors, timeout, and multiple valid outputs.
- [x] **Integration Debugging & Verification:**
  - Resolved `target_ai_cases` LLM parameter leakage by separating generation parameters from LLM constructor parameters.
  - Resolved C++ parameter type normalization (`vector<int>& nums` -> `vector<int>`, parameter identifier separation, qualifier stripping, pointer preservation).
  - Implemented graceful degradation for Gemini 503 service unavailability (bounded retries, official examples retained, no fabricated cases).
  - Verified shared harness compilation and execution on Problem #1 (Two Sum) with 3/3 official examples passed and differential agreement recorded.
  - Added comprehensive regression tests (Tests A–E); all 114 backend tests passing.

**Gate:** Runner and evaluator tests pass; documented isolation boundaries exist; deterministic and live diagnostics verify C++17 compilation and execution on LeetCode problems before exposing execution through HTTP.


### Phase 5 — LangGraph Workflow Orchestration

- [x] Create typed `LeetForgeState` (`TypedDict`) with validation schemas and reducers.
- [x] Wire `StateGraph`, `START`, `END`, and conditional routing edges.
- [x] Implement deterministic node wrappers for retrieval, generation, testing, evaluation, and finalization.
- [x] Implement dependency injection container (`GraphDependencies`) for 100% offline testing.
- [x] Add optional in-memory checkpointing (`MemorySaver`) with thread-level isolation.
- [x] Implement non-duplicative streaming updates (`stream_mode="updates"`).
- [x] Route fetch failure, generation failure, test generation fallback, and unsupported signatures cleanly to `finalize_result`.
- [x] Add developer diagnostic (`backend/scripts/test_workflow.py`).
- [x] 145 total automated backend tests passing (114 baseline + 31 new Phase 5 tests).
- [x] Verified live workflow on Problem #1 (Two Sum) with 3/3 official examples passing and differential agreement.

**Gate:** End-to-end graph runs on fixtures and real C++ runner without external services; live problem demo works with streaming terminal diagnostic; no reflection loop in Phase 5.

### Phase 6 — LangGraph Reflection & Self-Correction

- [x] Implement Reflection Agent and diagnostic failure analyzer.
- [x] Implement bounded reflection → re-execute loop (configurable `MAX_REPAIR_ATTEMPTS`, default 3).
- [x] Preserve stable regression test sets across repair iterations without re-synthesizing tests.
- [x] Re-compile and re-evaluate repaired candidates against shared harness.
- [x] Add state history tracking (`repair_history`, repair attempt counts, candidate rollback tracking).
- [x] Test recoverable compile failure, recoverable runtime mismatch, unrecoverable failure, budget exhaustion, and regression rollback.
- [x] 169 total automated backend tests passing (145 baseline + 24 new Phase 6 tests).
- [x] Deterministic C++ compilation & execution test verifies end-to-end healing of flawed candidate from 0/3 to 3/3 passed.
- [x] Live reflection diagnostic verified on Problem #1 (skips reflection when passing, repairs via loop on `--force-bug`).

**Gate:** Bounded self-repair loop heals an intentionally flawed candidate on a supported problem within max attempts without infinite cycles. Passed: 169 tests pass; deterministic repair integration verified with real `g++` compilation.

### Phase 7 — REST API & Interactive Frontend

- [x] Add solve-job creation (`POST /api/v1/solves`, HTTP 202 Accepted), status (`GET /api/v1/solves/{job_id}`), and stage-event API endpoints (`GET /api/v1/solves/{job_id}/events` via SSE) in FastAPI.
- [x] Add normalized problem metadata endpoint (`GET /api/v1/problems/{problem_id}`).
- [x] Add health endpoints (`GET /health`, `GET /api/v1/health`).
- [x] Implement thread-safe in-memory `JobManager` coordinating async background workflow execution and SSE event streaming.
- [x] Implement complete Pydantic API response and request schemas (`HealthResponse`, `SolveJobCreateRequest`, `SolveJobCreateResponse`, `StageEvent`, `SolveJobStatusResponse`).
- [x] Configure CORS middleware for local frontend integration (`http://localhost:5173`, `http://localhost:3000`).
- [x] **Backend Hardening & Security Audit:**
  - Local C++ code execution disabled by default (`ENABLE_CODE_EXECUTION=false`); returns structured HTTP 403 when disabled.
  - Development server commands strictly document binding to `127.0.0.1`.
  - Public deployment explicitly prohibited without containerized sandbox (subprocess timeouts are not sandboxes).
  - Aligned repair budget: default 3, min 0, max 3; 0 disables self-repair reflection loop; backend config authoritatively bounds requests.
  - Concurrency protection: bounded concurrent solve jobs (`MAX_CONCURRENT_JOBS`, default 2); excess requests rejected with HTTP 429.
  - Guaranteed worker capacity release via `finally` blocks upon job completion or failure.
  - Bounded in-memory event logs (`MAX_EVENTS_PER_JOB`) and job history pruning (`MAX_JOBS_HISTORY`).
  - No diagnostic reference solutions leaked into normal API responses.
- [x] 196 total automated backend tests passing (169 baseline + 27 Phase 7 tests).
- [x] Live API diagnostic verified via `backend/scripts/test_api.py 1` (health, metadata, solve submission, real-time SSE streaming, and status polling).
- [x] Implement React problem-input and problem-details UI. (Phase 7/8 Frontend)
- [x] Add live workflow timeline, code tabs, complexity, and verification sections. (Phase 7/8 Frontend)
- [x] Test API JSON schemas and frontend/backend compatibility. (Phase 7/8 Frontend)
- [x] Handle disconnect/reconnect, loading, failure, and empty states. (Phase 7/8 Frontend)

**Gate:** Complete backend API implemented, security gated, concurrency bounded, contracts verified, SSE streaming operational, and 196 automated tests passing. Ready for frontend integration.



### Phase 8 — Complete Frontend Development & System Hardening

- [x] Scaffold Vite + React 19 + TypeScript + Tailwind CSS v4 frontend project.
- [x] Implement typed API integration layer mirroring FastAPI OpenAPI contracts (`types.ts`, `client.ts`, `problems.ts`, `solves.ts`).
- [x] Implement replay-safe SSE stream subscription hook (`useSolveEvents.ts`) with composite deduplication keys and terminal event teardown.
- [x] Implement dark-first IDE design system (`#0B0F14` base, `#111821` surface, `#17212B` elevation, `#263341` border, `#38BDF8` accent).
- [x] Implement read-only Monaco Editor with C++ syntax highlighting, line numbers, and copy actions (`CodeViewer.tsx`).
- [x] Implement solution comparison workspace with brute-force, optimized, and side-by-side tabs, and model complexity disclaimers (`SolutionWorkspace.tsx`).
- [x] Implement LangGraph workflow progress visualization with reflection loop cycles and live SSE log (`WorkflowTimeline.tsx`).
- [x] Implement evaluation results dashboard with official test pass rates, differential metrics, and per-case records (`TestResultsDashboard.tsx`).
- [x] Implement reflection history viewer with iteration selector, root-cause diagnosis, and code revision comparison (`ReflectionHistoryView.tsx`).
- [x] Implement security and quota alert handling (HTTP 403 when code execution is disabled, HTTP 429 when concurrency capacity is reached).
- [x] Automated frontend test suite: 13/13 Vitest tests passing (`api.test.ts`, `useSolveEvents.test.ts`, `components.test.tsx`).
- [x] Production build passes cleanly with `npm run build`.
- [x] Backend regression test suite: 196/196 pytest tests passing cleanly.

**Gate:** Complete frontend implemented, tested, and integrated with backend API contracts. Truth-in-labeling disclosures enforced. 196 backend tests passing without regressions.

---

## 13. Testing Plan

| Test type | Examples | Live external services? |
|---|---|---|
| Unit | ID validation, normalization, schema parsing, routing functions | No |
| Mocked LLM | Structured solution, invalid output, retry, schema mismatch | No |
| Runner integration | Compiles correct/incorrect C++, timeout, stderr, deterministic IO | No (requires local isolated runner) |
| Evaluator | Same output, different output, multiple valid outputs, invalid oracle | No |
| Graph integration | Success, reflection, attempt exhaustion, fetch failure | No |
| API contract | Create job, status poll, event format, error responses | No |
| Frontend | Input validation, timeline stages, code tabs, copy button | No |
| Smoke / E2E | Fetch a supported problem and solve via UI | Yes (explicitly enabled) |

**Initial benchmark set:** Start with a small curated suite covering arrays, strings, hashing, stacks, and two-pointer problems. Expand only as harness/validation adapters support those signatures. Record exactly which problems were run and whether verification was local or official.

---

## 14. Local Development & Configuration

### Suggested environment variables

```dotenv
# Backend — values provided locally; file .env is NOT committed
GOOGLE_API_KEY=your_key_here
GEMINI_MODEL=choose_a_model_id_available_to_your_account
MAX_REPAIR_ATTEMPTS=3
RUNNER_MODE=isolated
RUN_TIMEOUT_SECONDS=3
MAX_TEST_CASES=10
LOG_LEVEL=INFO

# Frontend (in frontend/.env.local, not committed)
VITE_API_BASE_URL=http://localhost:8000
```

- `.env.example` includes variable names and safe placeholders only.
- Choose and verify installed package versions during setup; commit a lockfile after confirming compatibility.
- Keep model/network calls opt-in for tests to avoid surprise quota usage.
- Update `README.md` with precise commands after the project scaffolding is actually implemented.

---

## 15. Deployment Strategy (Not an MVP Blocking Task)

**Local first:** Frontend via Vite; FastAPI backend; isolated C++ runner. Only advance to public deployment when execution isolation is verified.

**Later public architecture:** Static frontend hosting + long-lived backend/API + durable job storage/queue + isolated workers. Do not depend on ephemeral in-memory jobs, or attempt untrusted compilation inside a serverless request runtime without an appropriate isolated execution service.

**Monitoring:** Track safe, redacted per-stage events and job failures. Store only the minimal problem/solution/test information necessary for product functionality and debugging.

---

## 16. Risks & Mitigations

| Risk | Mitigation |
|---|---|
| LeetCode API changes / rate limits | Client abstraction, fixtures, timeouts, explicit failure states |
| Gemini output malformed | Pydantic structured output, bounded retries, prompt/schema tests |
| Brute-force answer wrong | Independent expectations, oracle reliability flag, never label agreement as proof |
| LLM-generated tests invalid | Schema-check tests and harness-compatible inputs |
| Multiple valid outputs | Problem-specific semantic validators; otherwise mark ambiguous |
| Diverse C++ method signatures | Document supported signatures; incremental adapter coverage |
| Generated code unsafe | Isolated sandbox, no network, tight resources, non-root execution |
| Graph retry loops | Hard maximum attempts, clear routing, regression history |
| Frontend/backend drift | Shared API schema, contract tests, typed TypeScript client |
| Long-running jobs | Event stream, cancellation/timeout policy, durable queue later |
| Uncontrolled LLM cost | Per-job budgets, caching, max calls / retries |

---

## 17. Project Management Rules for Antigravity

**Treat this `plan.md` as the primary reference for the project.**

1. Before any implementation phase, read the relevant sections of `plan.md` and inspect the current repository.
2. Implement **only the current phase**; do not generate the entire product prematurely.
3. Explain intended file changes before major modifications and preserve existing working code.
4. Keep LangChain and LangGraph as substantive dependencies, not decorative imports.
5. Do not replace the state graph with a custom while-loop orchestrator.
6. Keep LLM reasoning separate from deterministic fetching, compilation, and evaluation.
7. Validate every integration with automated tests and actual run output where feasible.
8. Do not install unnecessary dependencies or introduce databases/queues before needed.
9. Update the phase checkboxes and this document when decisions change; document why.
10. Never commit secrets, virtual environments, node_modules, build artifacts, or generated binaries.
11. End each phase with: files changed, commands run, pass/fail results, limitations, and next phase.
12. Use Git commits after passing the phase acceptance gate; do not claim code was tested unless it was.

**Standard prompt to give Antigravity at the beginning of a phase:**

> Read `plan.md` in full, inspect the current LeetForge repository, and implement **Phase N only**, following the architecture, data contracts, security constraints, and acceptance gate in the plan. Do not implement future phases. Run relevant tests, report exact outcomes and changed files, and update the plan's completed checkboxes only for work actually verified.

---

## 18. Decisions to Revisit (Open, Not Assumed)

- [ ] Select the exact supported Gemini model and confirm account access/cost limits.
- [ ] Choose the first set of supported LeetCode function signatures and fixtures.
- [ ] Select and validate the runner isolation mechanism for Windows local development and later hosting.
- [ ] Decide when to introduce SQLite graph checkpointing vs in-memory only.
- [ ] Decide deployment platform based on isolated worker requirements, not frontend hosting alone.
- [ ] Decide whether manual problem statement input is needed as a fallback when public LeetCode endpoints fail.

### Change log

| Date | Version | Change |
|---|---|---|
| 2026-10-27 | 0.8 | Hardened Gemini Quota & Workflow Timeline Truth-in-Labeling: Standardized `ErrorCategory.GEMINI_QUOTA_EXCEEDED` and `SolutionGenerationError(ValueError)`; disabled automatic retries on daily quota exhaustion; enforced downstream stage short-circuiting preventing any C++ execution or reflection on generation failure; added `error_category` and `failed_stage` to LangGraph state, `JobRecord`, and `SolveJobStatusResponse`; updated `WorkflowTimeline` to accurately distinguish genuinely completed stages from failed and skipped stages with clean, user-friendly messages and zero raw exception leaks; added comprehensive offline regression tests bringing backend suite to 200 passing tests and frontend suite to 14 passing tests. |
| 2026-10-27 | 0.7 | Completed Phase 8: Vite + React 19 + TypeScript + Tailwind CSS v4 frontend, Monaco editor read-only C++17 viewer, LangGraph workflow progress timeline with SSE deduplication, side-by-side solution comparison, test results & differential evaluation dashboard, reflection repair history, truth-in-labeling caveats, 13 frontend tests, and 196 backend tests passing. |
| 2026-10-26 | 0.6 | Completed Phase 7: FastAPI REST API, in-memory JobManager, SSE stage-event streaming, problem endpoint, concurrency protection (429), execution gating (403), repair budget (0-3), and 196 backend tests. |
| 2026-10-26 | 0.5 | Completed Phase 4: C++17 compilation engine, execution runner, deterministic shared test harness, JSON/type serializers & normalizers, output comparator (exact, order-insensitive, float tolerance), differential evaluator, diagnostic CLI, and 37 unit & integration tests (105 total). |
| 2026-10-26 | 0.4 | Completed Phase 3: LangChain solution generator (brute-force & optimized C++17), test generator (official extraction + AI targeted synthesis), shared test execution harness contract inference, Pydantic schemas, diagnostic CLI, and 21 unit tests (68 total). |
| 2026-10-26 | 0.3 | Completed Phase 2: LeetCode ingestion module (client, parser, schemas, exceptions), fixtures (two_sum, valid_parentheses, binary_tree_inorder), diagnostic CLI, and 31 unit tests (47 total). |
| 2026-10-26 | 0.2 | Completed Phase 1: FastAPI app, Pydantic Settings, LangChain ChatGoogleGenerativeAI adapter, structured output schema, 16 offline unit tests, diagnostic script. |
| 2026-10-26 | 0.1 | Initial end-to-end product plan, LangChain/LangGraph architecture, workflow, security constraints, phased roadmap |


---

## 19. Reference Documentation

These are implementation references, not dependencies to import blindly. Confirm APIs against the installed versions when building.

- LangGraph state and persistence: https://docs.langchain.com/oss/python/langgraph/persistence
- LangChain Google Gemini integration: https://reference.langchain.com/python/langchain-google-genai/langchain_google_genai
- Structured outputs for `ChatGoogleGenerativeAI`: https://reference.langchain.com/python/langchain-google-genai/chat_models/ChatGoogleGenerativeAI/with_structured_output
- SQLite checkpointer (optional): https://github.com/langchain-ai/langgraph/tree/main/libs/checkpoint-sqlite

---

**Definition of success:** A user can enter a supported LeetCode problem ID in a working frontend, see a traceable LangGraph workflow powered by LangChain/Gemini, receive both C++17 approaches, inspect safe local test evidence and any correction attempts, and understand the **actual level of verification**—without the application making unsupported correctness claims.
