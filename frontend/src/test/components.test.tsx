import { describe, it, expect, vi } from 'vitest'
import '@testing-library/jest-dom/vitest'
import { render, screen } from '@testing-library/react'
import { BrowserRouter } from 'react-router-dom'
import { ProblemStatement } from '../components/problems/ProblemStatement'
import { TestResultsDashboard } from '../components/execution/TestResultsDashboard'
import { ReflectionHistoryView } from '../components/execution/ReflectionHistoryView'
import { WorkflowTimeline } from '../components/workflow/WorkflowTimeline'
import { Header } from '../components/layout/Header'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import type { LeetCodeProblem, EvaluationSummary, RepairAttempt } from '../api/types'

// Mock Monaco Editor for test environment
vi.mock('@monaco-editor/react', () => ({
  default: ({ value }: { value: string }) => <div data-testid="mock-monaco-editor">{value}</div>,
  loader: { config: vi.fn() },
}))

describe('Frontend UI Components', () => {
  const sampleProblem: LeetCodeProblem = {
    problem_id: 1,
    title: 'Two Sum',
    slug: 'two-sum',
    difficulty: 'Easy',
    description_html: '<p>Given an array of integers <code>nums</code> and an integer <code>target</code>, return indices.</p>',
    description_text: 'Given an array of integers nums and an integer target, return indices.',
    constraints: ['2 <= nums.length <= 10^4', '-10^9 <= nums[i] <= 10^9'],
    examples: [
      {
        input: 'nums = [2,7,11,15], target = 9',
        output: '[0,1]',
        explanation: 'Because nums[0] + nums[1] == 9, we return [0, 1].',
      },
    ],
    example_testcases: '[2,7,11,15]\n9',
    cpp_starter_code: 'class Solution {\npublic:\n    vector<int> twoSum(vector<int>& nums, int target) {\n        \n    }\n};',
    topic_tags: ['Array', 'Hash Table'],
    is_paid_only: false,
    source_url: 'https://leetcode.com/problems/two-sum/',
  }

  it('renders problem title, difficulty, and sanitized description', () => {
    render(
      <BrowserRouter>
        <ProblemStatement problem={sampleProblem} />
      </BrowserRouter>
    )

    expect(screen.getByText('#1')).toBeInTheDocument()
    expect(screen.getByText('Two Sum')).toBeInTheDocument()
    expect(screen.getByText('Easy')).toBeInTheDocument()
    expect(screen.getByText('Array')).toBeInTheDocument()
    expect(screen.getByText('Hash Table')).toBeInTheDocument()
    expect(screen.getByText(/2 <= nums\.length <= 10\^4/)).toBeInTheDocument()
  })

  it('displays mandatory truth-in-labeling notice on successful evaluation', () => {
    const sampleEvaluation: EvaluationSummary = {
      problem_id: 1,
      total_test_cases: 3,
      official_cases_evaluated: 3,
      official_cases_passed: 3,
      ai_cases_evaluated: 0,
      differential_cases_compared: 3,
      differential_agreements: 3,
      differential_mismatches: 0,
      compilation_errors: 0,
      runtime_errors: 0,
      timeouts: 0,
      overall_verdict: 'official_examples_passed',
      confidence_assessment: 'Passed 3/3 official examples.',
      baseline_report: null,
      optimized_report: null,
      case_evaluations: [
        {
          test_case_id: 'tc-1',
          name: 'Example 1',
          category: 'official_example',
          source: 'official_example',
          expected_output_status: 'official',
          baseline_output: '[0, 1]',
          optimized_output: '[0, 1]',
          expected_output: '[0, 1]',
          baseline_status: 'success',
          optimized_status: 'success',
          official_passed: true,
          differential_agreement: true,
          verdict: 'passed',
          details: null,
        },
      ],
      notes: [],
    }

    render(<TestResultsDashboard evaluation={sampleEvaluation} />)

    // Verify Truth in Labeling Caveat is rendered:
    expect(
      screen.getByText(/Correctness on unseen inputs or extreme edge constraints is not guaranteed/i)
    ).toBeInTheDocument()
    expect(screen.getByText('3 / 3')).toBeInTheDocument()
    expect(screen.getByText('Differential Checks')).toBeInTheDocument()
  })

  it('renders "No repair needed" when candidates passed without reflection', () => {
    render(
      <ReflectionHistoryView
        repairHistory={[]}
        repairStatus="not_needed"
        repairAttempts={0}
      />
    )

    expect(screen.getByText('No Repair Needed')).toBeInTheDocument()
    expect(
      screen.getByText(/passed the available official examples on the first attempt/i)
    ).toBeInTheDocument()
  })

  it('renders reflection attempt details, root cause analysis, and outcome', () => {
    const sampleRepairAttempt: RepairAttempt = {
      attempt_number: 1,
      candidate_type: 'optimized',
      failure_type: 'runtime_error',
      original_code: 'class Solution { int bug; };',
      corrected_code: 'class Solution { int fixed; };',
      reflection_analysis: 'Vector index was out of bounds on empty array.',
      generation_status: 'success',
      evaluation_verdict: 'official_examples_passed',
      evaluation_summary: 'Re-evaluation passed all official tests.',
      official_cases_passed: 3,
      official_cases_evaluated: 3,
      differential_agreements: 3,
      is_improvement: true,
      is_regression: false,
    }

    render(
      <ReflectionHistoryView
        repairHistory={[sampleRepairAttempt]}
        repairStatus="improved"
        repairAttempts={1}
      />
    )

    expect(screen.getByText('Iteration #1')).toBeInTheDocument()
    expect(screen.getByText('Vector index was out of bounds on empty array.')).toBeInTheDocument()
    expect(screen.getByText('Improvement')).toBeInTheDocument()
  })

  it('renders workflow timeline stages', () => {
    render(
      <WorkflowTimeline
        currentStage="evaluate_candidates"
        status="running"
        events={[]}
        repairAttempts={0}
        repairHistory={[]}
      />
    )

    expect(screen.getByText('1. Fetch Problem')).toBeInTheDocument()
    expect(screen.getByText('2. Generate Solutions')).toBeInTheDocument()
    expect(screen.getByText('3. Generate Tests')).toBeInTheDocument()
    expect(screen.getByText('4. Evaluate Candidates')).toBeInTheDocument()
    expect(screen.getByText('5. Finalize Results')).toBeInTheDocument()
  })

  it('correctly labels completed, failed, and skipped stages upon Gemini quota failure', () => {
    const quotaError =
      'Gemini API quota exceeded. Solution generation is temporarily unavailable. Please check your quota or try again after it resets.'

    render(
      <WorkflowTimeline
        currentStage="finalize_result"
        status="failed"
        failedStage="generate_solutions"
        errorCategory="GEMINI_QUOTA_EXCEEDED"
        hasProblem={true}
        hasSolutions={false}
        hasTests={false}
        hasEvaluation={false}
        error={quotaError}
        events={[
          {
            job_id: 'job-1',
            stage: 'fetch_problem',
            event: 'stage_completed',
            message: 'Retrieved Two Sum',
            timestamp: new Date().toISOString(),
          },
          {
            job_id: 'job-1',
            stage: 'generate_solutions',
            event: 'stage_failed',
            message: 'Solution generation failed',
            timestamp: new Date().toISOString(),
          },
        ]}
      />
    )

    // Check error banner and category badge
    expect(screen.getByText('GEMINI_QUOTA_EXCEEDED')).toBeInTheDocument()
    expect(screen.getByText(quotaError)).toBeInTheDocument()
    expect(screen.getByText(/Failed at:/i)).toBeInTheDocument()
    expect(screen.getAllByText('generate_solutions').length).toBeGreaterThan(0)

    // Stages verification:
    // 1. Fetch Problem -> completed
    // 2. Generate Solutions -> failed
    // 3. Generate Tests -> skipped
    // 4. Evaluate Candidates -> skipped
    // 5. Finalize Results -> completed
    const badges = screen.getAllByRole('generic').filter((el) =>
      ['completed', 'failed', 'skipped'].includes(el.textContent || '')
    )
    const badgeTexts = badges.map((b) => b.textContent)
    expect(badgeTexts).toContain('completed')
    expect(badgeTexts).toContain('failed')
    expect(badgeTexts).toContain('skipped')

    // Ensure raw traceback string and raw API exceptions are NOT displayed to user
    expect(screen.queryByText(/Traceback \(most recent call last\)/i)).not.toBeInTheDocument()
    expect(screen.queryByText(/RESOURCE_EXHAUSTED/i)).not.toBeInTheDocument()
  })

  it('renders official brand logo in Header linking to home', () => {
    const testQueryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    })

    render(
      <QueryClientProvider client={testQueryClient}>
        <BrowserRouter>
          <Header />
        </BrowserRouter>
      </QueryClientProvider>
    )

    const logoImg = screen.getByAltText('LeetForge')
    expect(logoImg).toBeInTheDocument()
    expect(logoImg).toHaveAttribute('src', '/branding/leetforge-logo.png')

    const homeLink = screen.getByLabelText('LeetForge Home')
    expect(homeLink).toHaveAttribute('href', '/')
    expect(screen.getByText('Algorithm Workbench')).toBeInTheDocument()
  })

  it('displays code execution disabled notice when overall_verdict is not_performed', () => {
    const disabledEvaluation: EvaluationSummary = {
      problem_id: 1,
      total_test_cases: 3,
      official_cases_evaluated: 0,
      official_cases_passed: 0,
      ai_cases_evaluated: 0,
      differential_cases_compared: 0,
      differential_agreements: 0,
      differential_mismatches: 0,
      compilation_errors: 0,
      runtime_errors: 0,
      timeouts: 0,
      overall_verdict: 'not_performed',
      confidence_assessment: 'Local C++ code execution is disabled on the server.',
      baseline_report: null,
      optimized_report: null,
      case_evaluations: [],
      notes: ['Code execution skipped.'],
    }

    render(<TestResultsDashboard evaluation={disabledEvaluation} />)

    expect(screen.getByText(/Verification Not Performed — Code Execution Disabled/i)).toBeInTheDocument()
    expect(screen.getByText(/Local C\+\+ code execution is disabled on the server\./i)).toBeInTheDocument()
    expect(screen.getAllByText('Skipped').length).toBeGreaterThanOrEqual(3)
  })

  it('renders neutral connection warning in WorkflowTimeline during SSE interruption without claiming execution error', () => {
    render(
      <WorkflowTimeline
        currentStage="generate_solutions"
        status="running"
        events={[]}
        repairAttempts={0}
        repairHistory={[]}
        error={null}
        connectionWarning="Live updates interrupted; status polling continues"
      />
    )

    expect(screen.getByText('Live updates interrupted; status polling continues')).toBeInTheDocument()
    expect(screen.queryByText(/Execution error/i)).not.toBeInTheDocument()
  })

  it('prioritizes execution error banner over connection warning if job fails', () => {
    render(
      <WorkflowTimeline
        currentStage="finalize_result"
        status="failed"
        events={[]}
        repairAttempts={0}
        repairHistory={[]}
        error="Backend workflow terminated unexpectedly"
        connectionWarning="Live updates interrupted; status polling continues"
      />
    )

    expect(screen.getByText('Execution error')).toBeInTheDocument()
    expect(screen.getByText('Backend workflow terminated unexpectedly')).toBeInTheDocument()
    expect(screen.queryByText('Live updates interrupted; status polling continues')).not.toBeInTheDocument()
  })

  it('displays Judge0 isolated sandbox notice when evaluated via remote sandbox', () => {
    const judge0Evaluation: EvaluationSummary = {
      problem_id: 1,
      total_test_cases: 3,
      official_cases_evaluated: 3,
      official_cases_passed: 3,
      ai_cases_evaluated: 0,
      differential_cases_compared: 3,
      differential_agreements: 3,
      differential_mismatches: 0,
      compilation_errors: 0,
      runtime_errors: 0,
      timeouts: 0,
      overall_verdict: 'official_examples_passed',
      confidence_assessment: 'Passed 3/3 official examples in Judge0 sandbox.',
      execution_backend: 'judge0',
      baseline_report: null,
      optimized_report: null,
      case_evaluations: [],
      notes: [],
    }

    render(<TestResultsDashboard evaluation={judge0Evaluation} />)

    expect(screen.getByText(/Official Example Verification Passed \(Judge0 Isolated Sandbox\)/i)).toBeInTheDocument()
    expect(screen.getByText(/Judge0 C\+\+17/i)).toBeInTheDocument()
    expect(screen.getByText('3 / 3')).toBeInTheDocument()
  })

  it('displays unsupported signature notice when overall_verdict is unsupported', () => {
    const unsupportedEvaluation: EvaluationSummary = {
      problem_id: 206,
      total_test_cases: 3,
      official_cases_evaluated: 0,
      official_cases_passed: 0,
      ai_cases_evaluated: 0,
      differential_cases_compared: 0,
      differential_agreements: 0,
      differential_mismatches: 0,
      compilation_errors: 0,
      runtime_errors: 0,
      timeouts: 0,
      overall_verdict: 'unsupported',
      confidence_assessment: 'ListNode* return type is outside supported execution MVP subset.',
      execution_backend: 'judge0',
      baseline_report: null,
      optimized_report: null,
      case_evaluations: [],
      notes: ['Custom pointer structures unsupported.'],
    }

    render(<TestResultsDashboard evaluation={unsupportedEvaluation} />)

    expect(screen.getByText(/Problem Signature Unsupported for Execution/i)).toBeInTheDocument()
    expect(screen.getByText(/ListNode\* return type is outside supported execution MVP subset\./i)).toBeInTheDocument()
    expect(screen.getAllByText('Unsupported').length).toBeGreaterThanOrEqual(3)
  })
})


