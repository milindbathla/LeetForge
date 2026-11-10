/**
 * LeetForge TypeScript API Contract Definitions
 * Strictly aligned with FastAPI OpenAPI schemas and Pydantic models.
 */

export interface ProblemExample {
  input: string | null
  output: string | null
  explanation: string | null
}

export interface LeetCodeProblem {
  problem_id: number
  title: string
  slug: string
  difficulty: 'Easy' | 'Medium' | 'Hard'
  description_html: string
  description_text: string
  constraints: string[]
  examples: ProblemExample[]
  example_testcases: string | null
  cpp_starter_code: string | null
  topic_tags: string[]
  is_paid_only: boolean
  source_url: string
}

export interface AlgorithmSolution {
  approach_name: string
  explanation: string
  code: string
  time_complexity: string
  space_complexity: string
  key_data_structures: string[]
  edge_cases_handled: string[]
  generation_status: 'generated_unverified' | 'generation_failed'
}

export interface SolutionGenerationResult {
  problem_id: number
  title: string
  slug: string
  brute_force: AlgorithmSolution
  optimized: AlgorithmSolution
  starter_code_used: string | null
  generation_status: 'generated_unverified' | 'generation_failed'
  notes: string[]
}

export type ComparisonStrategy =
  | 'exact_match'
  | 'order_insensitive_array'
  | 'in_place_modification'
  | 'linked_list_equality'
  | 'tree_equality'
  | 'float_tolerance'
  | 'custom_checker'

export interface HarnessContract {
  problem_id: number
  method_name: string
  argument_types: string[]
  return_type: string
  comparison_strategy: ComparisonStrategy
  supports_differential_testing: boolean
  is_supported_for_execution: boolean
  unsupported_reason: string | null
}

export interface TestCase {
  id: string
  name: string
  category: 'official_example' | 'boundary' | 'normal' | 'edge_case' | 'adversarial' | string
  input_data: string
  expected_output: string | null
  expected_output_status: 'official' | 'independently_verified' | 'unverified' | 'unknown'
  source: 'official_example' | 'ai_generated' | 'deterministic_generated'
  explanation: string | null
}

export interface TestGenerationResult {
  problem_id: number
  test_cases: TestCase[]
  total_cases: number
  official_count: number
  ai_generated_count: number
  harness_contract: HarnessContract | null
  notes: string[]
}

export type VerificationVerdict =
  | 'official_examples_passed'
  | 'official_example_failed'
  | 'differential_agreement'
  | 'differential_mismatch'
  | 'compilation_error'
  | 'runtime_error'
  | 'timeout'
  | 'unsupported'
  | 'inconclusive'
  | 'not_performed'

export type ExecutionStatus = 'success' | 'compilation_error' | 'runtime_error' | 'timeout'

export interface TestCaseEvaluation {
  test_case_id: string
  name: string
  category: string
  source: string
  expected_output_status: string
  baseline_output: unknown
  optimized_output: unknown
  expected_output: unknown
  baseline_status: ExecutionStatus | null
  optimized_status: ExecutionStatus | null
  official_passed: boolean | null
  differential_agreement: boolean | null
  verdict: string
  details: string | null
}

export interface CandidateExecutionReport {
  candidate_name: string
  compiled: boolean
  compiler_output: string | null
  binary_path: string | null
  execution_status: ExecutionStatus
  tests_passed: number
  tests_failed: number
  tests_timed_out: number
  tests_error: number
  total_tests: number
}

export interface EvaluationSummary {
  problem_id: number
  total_test_cases: number
  official_cases_evaluated: number
  official_cases_passed: number
  ai_cases_evaluated: number
  differential_cases_compared: number
  differential_agreements: number
  differential_mismatches: number
  compilation_errors: number
  runtime_errors: number
  timeouts: number
  overall_verdict: VerificationVerdict
  confidence_assessment: string
  baseline_report: CandidateExecutionReport | null
  optimized_report: CandidateExecutionReport | null
  case_evaluations: TestCaseEvaluation[]
  execution_backend?: 'local' | 'judge0' | 'none' | string | null
  notes: string[]
}

export type FailureType =
  | 'compilation_error'
  | 'runtime_error'
  | 'timeout'
  | 'official_example_mismatch'
  | 'differential_mismatch'
  | 'unsupported'
  | 'none'

export interface RepairAttempt {
  attempt_number: number
  candidate_type: 'optimized' | 'brute_force'
  failure_type: FailureType
  original_code: string
  corrected_code: string | null
  reflection_analysis: string | null
  generation_status: 'success' | 'failed' | 'rejected' | 'identical_code'
  evaluation_verdict: string | null
  evaluation_summary: string | null
  official_cases_passed: number | null
  official_cases_evaluated: number | null
  differential_agreements: number | null
  is_improvement: boolean | null
  is_regression: boolean | null
}

export interface SolveJobCreateRequest {
  problem_id: number
  max_repairs?: number
}

export interface SolveJobCreateResponse {
  job_id: string
  problem_id: number
  status: 'pending' | 'running' | 'completed' | 'failed' | 'unsupported' | 'inconclusive'
  created_at: string
}

export interface StageEvent {
  job_id: string
  stage: string
  event: 'stage_started' | 'stage_completed' | 'stage_failed' | 'job_completed' | 'job_failed' | string
  message: string
  timestamp: string
  data?: Record<string, unknown> | null
}

export type JobStatus =
  | 'pending'
  | 'running'
  | 'completed'
  | 'failed'
  | 'unsupported'
  | 'inconclusive'
  | 'not_performed'

export type RepairStatus =
  | 'not_needed'
  | 'disabled'
  | 'in_progress'
  | 'improved'
  | 'budget_exhausted'
  | 'failed'
  | 'halted_identical_code'
  | 'halted_regression'

export interface SolveJobStatusResponse {
  job_id: string
  problem_id: number
  status: JobStatus
  current_stage: string
  created_at: string
  updated_at: string
  problem: LeetCodeProblem | null
  solutions: SolutionGenerationResult | null
  test_generation: TestGenerationResult | null
  evaluation: EvaluationSummary | null
  repair_attempts: number
  repair_status: RepairStatus
  repair_history: RepairAttempt[]
  warnings: string[]
  error: string | null
  error_category?: string | null
  failed_stage?: string | null
}

export interface ApiError {
  status: number
  message: string
  detail?: unknown
  isExecutionDisabled?: boolean
  isRateLimited?: boolean
  isNotFound?: boolean
}
