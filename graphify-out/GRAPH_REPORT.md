# Graph Report - LeetForge  (2026-10-29)

## Corpus Check
- 150 files · ~361,071 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 7 file(s) not represented in the graph (top: (none) 2, .css 2, .example 1)

## Summary
- 1533 nodes · 3904 edges · 90 communities (71 shown, 19 thin omitted)
- Extraction: 90% EXTRACTED · 10% INFERRED · 0% AMBIGUOUS · INFERRED: 398 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `f9328a9c`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- TestGenerationResult
- jobs.py
- test_graph_nodes.py
- package.json
- LeetCodeProblem
- execute_binary
- VerificationVerdict
- LeetCodeClient
- normalize_test_input
- config.py
- test_phase4_regressions.py
- test_evaluator.py
- workflow.py
- get_gemini_client
- types.ts
- leetcode/client.py
- test_graph_workflow.py
- LeetForge
- JobPage.tsx
- nodes.py
- execution/__init__.py
- LeetCodeAPIError
- Settings
- test_api_v1_problems.py
- test_leetcode_parser.py
- compare_outputs
- JobRecord
- generate_harness_code
- .create_job
- compilerOptions
- LeetForge — Frontend Design Specification
- main.py
- react
- api/__init__.py
- compilerOptions
- test_api_v1_solves.py
- JobManager
- graph/__init__.py
- leetcode/schemas.py
- create_solve_job
- test_leetcode_client.py
- pytest
- serialize_graph_state
- reflector.py
- compiler.py
- evaluator.py
- ui-interactions.test.tsx
- test_test_generator.py
- stream_solve_job_events
- HealthResponse
- ._resolve_slug_via_graphql
- LeetCodeRateLimitError
- LeetCodeTimeoutError
- compile_cpp_source
- .oxlintrc.json
- scripts
- SolutionGenerationResult
- create_leetforge_workflow
- useSolveEvents.ts
- sample_problem
- tsconfig.json
- leetforge-backend
- LeetForge — Frontend Performance Audit & Optimization Plan (Phase 9)
- create_initial_state
- ProblemPage.tsx
- LeetForge — Product Plan, Architecture & Workflow
- LeetForgeState
- Product
- 12. Development Phases & Acceptance Gates
- serialize_arg_to_line
- test_regression_test_a_target_ai_cases_not_forwarded_to_llm_constructor
- mock_solution_output
- React + TypeScript + Vite
- 11. Reliability, Security & Correctness Rules
- 2. Scope & Product Requirements
- 6. Shared Graph State & Data Contracts
- test_workflow_exhausts_repair_budget
- 1. Product Vision
- 5. LangGraph Workflow (Source of Truth)
- 7. End-to-End User & Data Workflow
- 9. Frontend Product Design
- 8. Backend API (Planned)

## God Nodes (most connected - your core abstractions)
1. `LeetCodeProblem` - 81 edges
2. `SolutionGenerationResult` - 60 edges
3. `VerificationVerdict` - 57 edges
4. `TestGenerationResult` - 53 edges
5. `AlgorithmSolution` - 52 edges
6. `create_initial_state()` - 51 edges
7. `create_leetforge_workflow()` - 50 edges
8. `Settings` - 46 edges
9. `GraphDependencies` - 45 edges
10. `HarnessContract` - 44 edges

## Surprising Connections (you probably didn't know these)
- `Change log` --references--> `JobRecord`  [INFERRED]
  plan.md → backend/app/api/jobs.py
- `Phase 7 — REST API & Interactive Frontend` --references--> `JobManager`  [INFERRED]
  plan.md → backend/app/api/jobs.py
- `Architecture Highlights` --references--> `JobManager`  [INFERRED]
  README.md → backend/app/api/jobs.py
- `Key State Design Invariants:` --references--> `serialize_graph_state()`  [INFERRED]
  README.md → backend/app/graph/state.py
- `1. Gemini Parameter Forwarding Isolation` --references--> `generate_test_cases()`  [INFERRED]
  README.md → backend/app/agents/test_generator.py

## Import Cycles
- None detected.

## Communities (90 total, 19 thin omitted)

### Community 0 - "TestGenerationResult"
Cohesion: 0.11
Nodes (16): evaluate_problem_solutions(), ComparisonStrategy, HarnessContract, TestCase, TestGenerationResult, run_deterministic_verification(), _mock_tests(), test_integration_intentionally_buggy_solution_fails() (+8 more)

### Community 1 - "jobs.py"
Cohesion: 0.12
Nodes (5): SolveJobStatusResponse, RepairAttempt, RepairHistory, test_repair_attempt_tracking(), test_repair_history_model()

### Community 2 - "test_graph_nodes.py"
Cohesion: 0.10
Nodes (12): GraphNodes, test_evaluate_candidates_success(), test_fetch_problem_invalid_id(), test_fetch_problem_retrieval_failure(), test_fetch_problem_success(), test_finalize_result_completed(), test_finalize_result_unsupported_contract(), test_finalize_result_with_error() (+4 more)

### Community 3 - "package.json"
Cohesion: 0.06
Nodes (44): dependencies, lucide-react@^1.61.0, @monaco-editor/react@^4.7.0, react@^19.3.1, react-dom@^19.3.1, react-router-dom@^7.18.4, recharts@^3.10.1, tailwindcss@^4.3.3 (+36 more)

### Community 4 - "LeetCodeProblem"
Cohesion: 0.14
Nodes (12): GraphDependencies, LeetCodeProblem, ReflectionResult, _make_problem(), _make_solutions(), test_workflow_detects_identical_code_halts_loop(), test_workflow_rollback_on_regression(), test_workflow_triggers_reflection_and_heals() (+4 more)

### Community 5 - "execute_binary"
Cohesion: 0.16
Nodes (6): execute_binary(), test_execute_binary_missing_file(), test_execute_binary_output_limit_exceeded(), test_execute_binary_runtime_error(), test_execute_binary_success_and_json_parsing(), test_execute_binary_timeout()

### Community 6 - "VerificationVerdict"
Cohesion: 0.12
Nodes (15): analyze_evaluation_failure(), _format_payload(), sanitize_diagnostic_text(), TestCaseEvaluation, VerificationVerdict, FailureType, _mock_evaluation(), _make_eval_summary() (+7 more)

### Community 7 - "LeetCodeClient"
Cohesion: 0.07
Nodes (13): LeetCodeClient, test_get_problem_access_restricted_403_raises(), test_get_problem_cloudflare_challenge_raises_service_unavailable(), test_get_problem_empty_graphql_response_raises_not_found(), test_get_problem_malformed_json_raises_parse_error(), test_get_problem_paid_only_handling(), test_get_problem_require_unrestricted_raises_on_paid_only(), test_get_problem_server_500_retries_and_raises() (+5 more)

### Community 8 - "normalize_test_input"
Cohesion: 0.11
Nodes (9): InvalidInputError, normalize_expected_output(), normalize_test_input(), test_normalize_expected_output(), test_normalize_test_input_json_array(), test_normalize_test_input_json_dict_arguments(), test_normalize_test_input_leetcode_assignments(), test_normalize_test_input_rejects_empty_and_mismatch() (+1 more)

### Community 9 - "config.py"
Cohesion: 0.13
Nodes (4): generate_test_cases(), run_diagnostic(), run_diagnostic(), test_regression_test_e_ai_generation_503_graceful_fallback()

### Community 10 - "test_phase4_regressions.py"
Cohesion: 0.09
Nodes (10): infer_harness_contract(), clean_cpp_type(), parse_cpp_parameter_decl(), split_cpp_params(), test_regression_test_b_infer_harness_contract_normalizes_starter(), test_regression_test_b_parameter_normalization(), test_clean_cpp_type(), test_parse_cpp_parameter_decl() (+2 more)

### Community 11 - "test_evaluator.py"
Cohesion: 0.19
Nodes (11): CompilationResult, ExecutionResult, _make_dummy_solution_result(), _make_dummy_test_result(), test_evaluator_all_official_and_differential_pass(), test_evaluator_compilation_failure(), test_evaluator_differential_mismatch(), mock_compile() (+3 more)

### Community 12 - "workflow.py"
Cohesion: 0.12
Nodes (8): route_after_evaluation(), route_after_fetch(), route_after_solutions(), test_route_after_fetch_failure(), test_route_after_fetch_success(), test_route_after_solutions_failure(), test_route_after_solutions_success(), Conditional Routing (`app/graph/routing.py`)

### Community 13 - "get_gemini_client"
Cohesion: 0.09
Nodes (11): get_gemini_client(), get_structured_llm(), DiagnosticResponse, run_diagnostic(), test_adapter_is_mockable_and_does_not_call_external_api(), test_model_initialization_raises_error_without_credentials(), test_model_initialization_with_configured_model(), test_model_initialization_with_explicit_override() (+3 more)

### Community 14 - "types.ts"
Cohesion: 0.13
Nodes (20): CandidateExecutionReport, ComparisonStrategy, ExecutionStatus, FailureType, HarnessContract, JobStatus, ProblemExample, RepairAttempt (+12 more)

### Community 15 - "leetcode/client.py"
Cohesion: 0.16
Nodes (7): get_problem_details(), get_problem(), InvalidProblemIDError, LeetCodeError, ProblemNotFoundError, ProblemParseError, run_diagnostic()

### Community 16 - "test_graph_workflow.py"
Cohesion: 0.17
Nodes (14): _make_mock_evaluation(), _make_mock_problem(), _make_mock_solutions(), _make_mock_tests(), test_solve_problem_convenience_helper(), test_workflow_checkpointing_in_memory(), test_workflow_full_success_path(), test_workflow_solution_generation_failure_short_circuits() (+6 more)

### Community 17 - "LeetForge"
Cohesion: 0.05
Nodes (41): 1. Prerequisites, 2. Create and Activate Virtual Environment, 3. Install Backend Dependencies, Architecture Highlights, Architecture & Roadmap Overview, Backend, Backend Directory Structure, C++ Execution & Evaluation Architecture (+33 more)

### Community 18 - "JobPage.tsx"
Cohesion: 0.14
Nodes (27): LeetCodeProblem, ReflectionHistoryView(), TestResultsDashboard(), ProblemStatement(), ProblemStatementProps, sanitizeHtml(), SolutionWorkspace(), Alert() (+19 more)

### Community 19 - "nodes.py"
Cohesion: 0.07
Nodes (15): _extract_primary_method_name(), generate_solutions(), _LLMSolutionOutput, classify_llm_exception(), ErrorCategory, SolutionGenerationError, MockResourceExhausted, test_classify_llm_exception_gemini_429_quota() (+7 more)

### Community 20 - "execution/__init__.py"
Cohesion: 0.13
Nodes (8): ComparisonError, CompilationError, CompilationTimeoutError, CompilerNotFoundError, ExecutionError, OutputLimitExceededError, RunnerRuntimeError, RunnerTimeoutError

### Community 21 - "LeetCodeAPIError"
Cohesion: 0.11
Nodes (4): LeetCodeAPIError, LeetCodeServiceUnavailableError, ProblemAccessRestrictedError, test_get_problem_service_unavailable_returns_503()

### Community 22 - "Settings"
Cohesion: 0.13
Nodes (8): Settings, test_default_settings(), test_empty_string_credentials_handled_cleanly(), test_environment_variables_loaded(), test_google_api_key_fallback_alias(), test_missing_credentials_handled_cleanly(), test_secrets_are_never_exposed_in_representations(), test_regression_test_a_generate_test_cases_separates_application_params()

### Community 23 - "test_api_v1_problems.py"
Cohesion: 0.10
Nodes (10): LeetCodeNetworkError, _sample_problem(), test_get_problem_invalid_id_returns_400(), test_get_problem_network_error_returns_502(), test_get_problem_not_found_returns_404(), test_get_problem_parse_error_returns_502(), test_get_problem_premium_restricted_returns_403(), test_get_problem_success() (+2 more)

### Community 24 - "test_leetcode_parser.py"
Cohesion: 0.07
Nodes (23): extract_constraints(), extract_cpp_starter_code(), extract_examples(), extract_topic_tags(), html_to_plain_text(), _parse_example_block_text(), parse_problem_data(), _prepare_soup() (+15 more)

### Community 25 - "compare_outputs"
Cohesion: 0.15
Nodes (7): _canonical_key(), _compare_float(), compare_outputs(), test_compare_outputs_exact_match(), test_compare_outputs_float_tolerance(), test_compare_outputs_none_handling(), test_compare_outputs_order_insensitive_array()

### Community 27 - "generate_harness_code"
Cohesion: 0.16
Nodes (8): UnsupportedTypeError, generate_harness_code(), _get_reader_call_for_type(), test_generate_harness_honors_unsupported_flag(), test_generate_harness_in_place_void(), test_generate_harness_rejects_unsupported_type(), test_generate_harness_two_sum(), test_generate_harness_valid_parentheses()

### Community 28 - ".create_job"
Cohesion: 0.19
Nodes (6): _mock_problem(), _mock_solutions(), test_job_manager_event_streaming_generator(), _run(), test_job_manager_lifecycle_completes_successfully(), _run()

### Community 29 - "compilerOptions"
Cohesion: 0.11
Nodes (18): compilerOptions, baseUrl, ignoreDeprecations, jsx, lib, module, moduleDetection, moduleResolution (+10 more)

### Community 30 - "LeetForge — Frontend Design Specification"
Cohesion: 0.05
Nodes (38): 10. Future design review checklist, 1. Product, users, and primary job, 2.1 Approach: distinctive, subject-led design, 2.2 Start with the most characteristic content, 2.3 Typography carries identity, 2.4 Every structural device conveys information, 2.5 Motion is evidence, not decoration, 2.6 Design content as carefully as visuals (+30 more)

### Community 31 - "main.py"
Cohesion: 0.11
Nodes (6): create_app(), health_check(), HealthResponse, test_application_operates_without_gemini_credentials(), test_health_endpoint_returns_200(), test_health_response_conforms_to_schema()

### Community 32 - "react"
Cohesion: 0.17
Nodes (16): fetchBackendHealth(), EvaluationSummary, App(), HomePage, JobPage, PageFallback(), ProblemPage, queryClient (+8 more)

### Community 34 - "compilerOptions"
Cohesion: 0.12
Nodes (16): compilerOptions, allowImportingTsExtensions, erasableSyntaxOnly, lib, module, moduleDetection, noEmit, noFallthroughCasesInSwitch (+8 more)

### Community 35 - "test_api_v1_solves.py"
Cohesion: 0.08
Nodes (16): get_job_manager(), SolveJobCreateResponse, get_settings(), main(), test_concurrency_limit_rejection_and_capacity_release(), test_create_solve_job_disabled_by_default(), test_create_solve_job_exceeds_server_repair_budget(), test_create_solve_job_explicit_enablement() (+8 more)

### Community 36 - "JobManager"
Cohesion: 0.21
Nodes (4): JobManager, test_capacity_released_after_failure(), test_no_diagnostic_fixture_leakage(), test_prevent_duplicate_execution()

### Community 37 - "graph/__init__.py"
Cohesion: 0.20
Nodes (6): GraphError, GraphEvaluationError, GraphGenerationError, GraphInvalidInputError, GraphRetrievalError, GraphTestGenerationError

### Community 38 - "leetcode/schemas.py"
Cohesion: 0.09
Nodes (12): CodeSnippet, ProblemExample, ProblemMetadata, sample_problem(), test_code_snippet_validation(), test_leetcode_problem_full_instantiation(), test_leetcode_problem_missing_required_fields_raises(), test_problem_example_instantiation_and_defaults() (+4 more)

### Community 39 - "create_solve_job"
Cohesion: 0.22
Nodes (3): ConcurrencyLimitExceededError, ExecutionDisabledError, create_solve_job()

### Community 40 - "test_leetcode_client.py"
Cohesion: 0.16
Nodes (5): get_problem_slug(), _load_fixture(), test_get_problem_graphql_errors_raises(), test_get_problem_success_with_mock(), test_module_level_helpers_delegate()

### Community 41 - "pytest"
Cohesion: 0.09
Nodes (12): FailureDiagnostic, test_algorithm_solution_rejects_empty_fields(), test_algorithm_solution_rejects_missing_class_solution(), test_algorithm_solution_rejects_standalone_main(), test_algorithm_solution_strips_markdown_code_fences(), test_algorithm_solution_valid_instantiation(), test_test_case_integrity_rejects_ai_marked_as_official(), test_failure_diagnostic_invalid_candidate() (+4 more)

### Community 42 - "serialize_graph_state"
Cohesion: 0.29
Nodes (3): serialize_graph_state(), test_serialize_graph_state_empty(), test_state_does_not_contain_credentials()

### Community 43 - "reflector.py"
Cohesion: 0.16
Nodes (8): _format_diagnostic_details(), _format_previous_attempts(), reflect_and_repair(), _make_problem(), test_format_diagnostic_details(), test_format_previous_attempts(), test_reflect_and_repair_retries_and_fails(), test_reflect_and_repair_success()

### Community 44 - "compiler.py"
Cohesion: 0.13
Nodes (5): get_default_compiler(), test_get_default_compiler_prefers_cxx_env(), require_local_compiler(), test_regression_test_c_shared_harness_compiles_with_gpp(), require_local_compiler()

### Community 45 - "evaluator.py"
Cohesion: 0.16
Nodes (4): EvaluationSummary, CandidateExecutionReport, ExecutionStatus, test_workflow_skips_reflection_when_evaluation_passes()

### Community 46 - "ui-interactions.test.tsx"
Cohesion: 0.19
Nodes (12): AlgorithmSolution, SolutionGenerationResult, FeaturedProblem, selectRandomBenchmarkProblems(), VERIFIED_BENCHMARK_POOL, ProblemDiscovery(), CodeViewer(), CodeViewerProps (+4 more)

### Community 47 - "test_test_generator.py"
Cohesion: 0.12
Nodes (9): _AITestCaseItem, _LLMTestOutput, test_generate_test_cases_extracts_official_and_ai_cases(), test_generate_test_cases_retries_on_llm_failure(), test_infer_harness_contract_in_place_modification(), test_infer_harness_contract_list_node(), test_infer_harness_contract_order_insensitive_array(), test_infer_harness_contract_tree_node() (+1 more)

### Community 49 - "HealthResponse"
Cohesion: 0.17
Nodes (5): HealthResponse, api_health(), test_openapi_schema_contains_all_v1_endpoints(), test_v1_health_endpoint_returns_200(), test_v1_health_response_schema()

### Community 51 - "LeetCodeRateLimitError"
Cohesion: 0.29
Nodes (3): LeetCodeRateLimitError, test_get_problem_rate_limit_returns_429(), test_get_problem_rate_limit_429_raises()

### Community 52 - "LeetCodeTimeoutError"
Cohesion: 0.29
Nodes (3): LeetCodeTimeoutError, test_get_problem_timeout_returns_504(), test_get_problem_timeout_retries_and_raises()

### Community 53 - "compile_cpp_source"
Cohesion: 0.18
Nodes (7): compile_cpp_source(), sanitize_compiler_output(), test_compile_invalid_cpp_source(), test_compile_missing_compiler(), test_compile_timeout_handling(), test_compile_valid_cpp_source(), test_sanitize_compiler_output()

### Community 54 - ".oxlintrc.json"
Cohesion: 0.33
Nodes (5): plugins, rules, react/only-export-components, react/rules-of-hooks, $schema

### Community 55 - "scripts"
Cohesion: 0.33
Nodes (6): scripts, build, dev, lint, preview, test

### Community 58 - "SolutionGenerationResult"
Cohesion: 0.10
Nodes (14): AlgorithmSolution, SolutionGenerationResult, _reference_create_job(), _buggy_solution_generator(), _generator(), main(), _reflection_with_fallback(), _solutions_generator_with_fallback() (+6 more)

### Community 59 - "create_leetforge_workflow"
Cohesion: 0.12
Nodes (7): route_after_failure_analysis(), route_after_reflect_and_repair(), create_leetforge_workflow(), solve_problem(), test_zero_repairs_disables_reflection_loop(), test_deterministic_langgraph_two_sum_execution(), test_workflow_retrieval_failure_short_circuits()

### Community 60 - "useSolveEvents.ts"
Cohesion: 0.24
Nodes (4): getSolveEventsUrl(), useSolveEvents(), UseSolveEventsOptions, MockEventSource

### Community 70 - "LeetForge — Frontend Performance Audit & Optimization Plan (Phase 9)"
Cohesion: 0.12
Nodes (15): 10. Remaining Limitations, 1. Build the Production Bundle, 1. Executive Summary, 2. Lighthouse Baseline Metrics, 2. Start the Production Preview, 3. Ensure FastAPI Backend Is Running, 4. Run the Automated 12-Run Audit Suite, 4. Source-File References (+7 more)

### Community 71 - "create_initial_state"
Cohesion: 0.16
Nodes (7): route_after_tests(), create_initial_state(), run_workflow_diagnostic(), test_route_after_tests_success(), test_route_after_tests_unsupported_contract(), test_route_after_tests_zero_cases(), test_create_initial_state_defaults()

### Community 72 - "ProblemPage.tsx"
Cohesion: 0.36
Nodes (8): apiClient(), LeetForgeApiError, fetchProblem(), createSolveJob(), getSolveJobStatus(), ApiError, SolveJobStatusResponse, RightTab

### Community 73 - "LeetForge — Product Plan, Architecture & Workflow"
Cohesion: 0.14
Nodes (14): 10. Proposed Repository Structure, 13. Testing Plan, 14. Local Development & Configuration, 15. Deployment Strategy (Not an MVP Blocking Task), 16. Risks & Mitigations, 17. Project Management Rules for Antigravity, 18. Decisions to Revisit (Open, Not Assumed), 19. Reference Documentation (+6 more)

### Community 75 - "Product"
Cohesion: 0.17
Nodes (11): Accessibility & Inclusion, Brand Commitments, Capabilities and Constraints, Evidence on Hand, Operating Context, Platform, Positioning, Product (+3 more)

### Community 76 - "12. Development Phases & Acceptance Gates"
Cohesion: 0.20
Nodes (10): 12. Development Phases & Acceptance Gates, Phase 0 — Repository & toolchain, Phase 1 — Backend foundation + LangChain model connection, Phase 2 — LeetCode ingestion, Phase 3 — LangChain solution and test generation, Phase 4 — Code execution and evaluation, Phase 5 — LangGraph Workflow Orchestration, Phase 6 — LangGraph Reflection & Self-Correction (+2 more)

### Community 77 - "serialize_arg_to_line"
Cohesion: 0.29
Nodes (4): SerializationError, serialize_arg_to_line(), test_serialize_arg_to_line_type_mismatch_raises(), test_serialize_arg_to_line_types()

### Community 78 - "test_regression_test_a_target_ai_cases_not_forwarded_to_llm_constructor"
Cohesion: 0.33
Nodes (5): test_regression_test_a_target_ai_cases_not_forwarded_to_llm_constructor(), 1. Gemini Parameter Forwarding Isolation, 3. Graceful Degradation for Gemini 503 / 429, 4. Remaining Limitations, Phase 4 Integration Debugging & Verification

### Community 80 - "React + TypeScript + Vite"
Cohesion: 0.50
Nodes (3): Expanding the Oxlint configuration, React Compiler, React + TypeScript + Vite

### Community 81 - "11. Reliability, Security & Correctness Rules"
Cohesion: 0.50
Nodes (4): 11. Reliability, Security & Correctness Rules, Correctness, Performance & costs, Security

### Community 82 - "2. Scope & Product Requirements"
Cohesion: 0.50
Nodes (4): 2. Scope & Product Requirements, Explicitly out of scope for MVP, MVP (required), Post-MVP (deliberately deferred)

### Community 83 - "6. Shared Graph State & Data Contracts"
Cohesion: 0.50
Nodes (4): 6. Shared Graph State & Data Contracts, Core Pydantic contracts, Proposed `SolverState`, Verification labels shown to users

### Community 85 - "1. Product Vision"
Cohesion: 0.67
Nodes (3): 1. Product Vision, Core user experience, Who it is for

### Community 86 - "5. LangGraph Workflow (Source of Truth)"
Cohesion: 0.67
Nodes (3): 5. LangGraph Workflow (Source of Truth), Node responsibilities, Routing & retry rules

### Community 87 - "7. End-to-End User & Data Workflow"
Cohesion: 0.67
Nodes (3): 7. End-to-End User & Data Workflow, Error paths, Happy path

### Community 88 - "9. Frontend Product Design"
Cohesion: 0.67
Nodes (3): 9. Frontend Product Design, Pages / panels (MVP), UX requirements

## Knowledge Gaps
- **1 isolated node(s):** `leetforge-backend`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 765 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **19 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `LeetCodeProblem` connect `LeetCodeProblem` to `TestGenerationResult`, `jobs.py`, `test_graph_nodes.py`, `LeetCodeClient`, `config.py`, `test_phase4_regressions.py`, `workflow.py`, `leetcode/client.py`, `test_graph_workflow.py`, `nodes.py`, `LeetCodeAPIError`, `Settings`, `test_api_v1_problems.py`, `test_leetcode_parser.py`, `JobRecord`, `.create_job`, `leetcode/schemas.py`, `reflector.py`, `compiler.py`, `test_test_generator.py`, `SolutionGenerationResult`, `create_leetforge_workflow`, `sample_problem`, `LeetForgeState`, `mock_solution_output`?**
  _High betweenness centrality (0.092) - this node is a cross-community bridge._
- **Are the 34 inferred relationships involving `LeetCodeProblem` (e.g. with `reflect_and_repair()` and `generate_solutions()`) actually correct?**
  _`LeetCodeProblem` has 34 INFERRED edges - model-reasoned connections that need verification._
- **What connects `leetforge-backend` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `TestGenerationResult` be split into smaller, more focused modules?**
  _Cohesion score 0.1141025641025641 - nodes in this community are weakly interconnected._
- **Why does `GraphDependencies` connect `LeetCodeProblem` to `TestGenerationResult`, `jobs.py`, `test_graph_nodes.py`, `JobManager`, `graph/__init__.py`, `pytest`, `workflow.py`, `evaluator.py`, `12. Development Phases & Acceptance Gates`, `nodes.py`, `test_workflow_exhausts_repair_budget`, `Settings`, `SolutionGenerationResult`, `create_leetforge_workflow`, `.create_job`?**
  _High betweenness centrality (0.039) - this node is a cross-community bridge._
- **Are the 12 inferred relationships involving `SolutionGenerationResult` (e.g. with `analyze_evaluation_failure()` and `JobRecord`) actually correct?**
  _`SolutionGenerationResult` has 12 INFERRED edges - model-reasoned connections that need verification._
- **Should `jobs.py` be split into smaller, more focused modules?**
  _Cohesion score 0.1225296442687747 - nodes in this community are weakly interconnected._