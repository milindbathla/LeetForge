import { describe, it, expect, vi, beforeEach } from 'vitest'
import '@testing-library/jest-dom/vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { BrowserRouter } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { SolutionWorkspace } from '../components/solutions/SolutionWorkspace'
import { CodeViewer } from '../components/solutions/CodeViewer'
import { TestResultsDashboard } from '../components/execution/TestResultsDashboard'
import { ReflectionHistoryView } from '../components/execution/ReflectionHistoryView'
import { WorkflowTimeline } from '../components/workflow/WorkflowTimeline'
import { ProblemDiscovery } from '../components/problems/ProblemDiscovery'
import {
  selectRandomBenchmarkProblems,
  VERIFIED_BENCHMARK_POOL,
} from '../components/problems/benchmarkPool'
import { ProblemPage } from '../pages/ProblemPage'
import { JobPage } from '../pages/JobPage'
import * as problemApi from '../api/problems'
import * as solvesApi from '../api/solves'
import type {
  LeetCodeProblem,
  SolutionGenerationResult,
  SolveJobStatusResponse,
} from '../api/types'

// Mock Monaco Editor
vi.mock('@monaco-editor/react', () => ({
  default: ({ value, options }: { value: string; options?: any }) => (
    <div data-testid="mock-monaco-editor" data-wordwrap={options?.wordWrap}>
      {value}
    </div>
  ),
  loader: { config: vi.fn() },
}))

// Mock API modules
vi.mock('../api/problems')
vi.mock('../api/solves')
vi.mock('../hooks/useSolveEvents', () => ({
  useSolveEvents: () => ({ events: [], error: null }),
}))

// Mock useParams to return id: 1 or jobId: test-job-1
vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual('react-router-dom')
  return {
    ...actual,
    useParams: () => ({ id: '1', jobId: 'test-job-1' }),
  }
})

describe('Phase 9 — Frontend UI Interactions & Regression Suite', () => {
  let queryClient: QueryClient

  const mockProblem: LeetCodeProblem = {
    problem_id: 1,
    title: 'Two Sum',
    slug: 'two-sum',
    difficulty: 'Easy',
    description_html: '<p>Given nums and target, return indices.</p>',
    description_text: 'Given nums and target, return indices.',
    constraints: ['2 <= nums.length <= 10^4'],
    examples: [{ input: 'nums = [2,7,11,15], target = 9', output: '[0,1]', explanation: 'Because nums[0] + nums[1] == 9, we return [0, 1].' }],
    example_testcases: '[2,7,11,15]\n9',
    cpp_starter_code: 'class Solution {\npublic:\n    vector<int> twoSum(vector<int>& nums, int target) {}\n};',
    topic_tags: ['Array', 'Hash Table'],
    is_paid_only: false,
    source_url: 'https://leetcode.com/problems/two-sum/',
  }

  const mockSolutions: SolutionGenerationResult = {
    problem_id: 1,
    title: 'Two Sum',
    slug: 'two-sum',
    starter_code_used: null,
    generation_status: 'generated_unverified',
    notes: [],
    brute_force: {
      approach_name: 'Nested Loop Scan',
      time_complexity: 'O(n^2)',
      space_complexity: 'O(1)',
      key_data_structures: ['vector<int>'],
      edge_cases_handled: ['minimum length array'],
      explanation: 'Examine each pair to find target sum.',
      code: '// Brute force implementation\nint findPair() { return 0; }',
      generation_status: 'generated_unverified',
    },
    optimized: {
      approach_name: 'Hash Map Lookup',
      time_complexity: 'O(n)',
      space_complexity: 'O(n)',
      key_data_structures: ['unordered_map<int, int>'],
      edge_cases_handled: ['duplicate elements', 'negative numbers'],
      explanation: 'Hash map stores seen complements for single-pass lookup.',
      code: '// Optimized hash map implementation\nint findPairFast() { return 1; }',
      generation_status: 'generated_unverified',
    },
  }

  const mockJobStatus: SolveJobStatusResponse = {
    job_id: 'test-job-1',
    problem_id: 1,
    status: 'completed',
    current_stage: 'finalize_result',
    failed_stage: null,
    error: null,
    error_category: null,
    repair_attempts: 0,
    repair_status: 'not_needed',
    repair_history: [],
    warnings: [],
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString(),
    problem: mockProblem,
    solutions: mockSolutions,
    test_generation: null,
    evaluation: {
      problem_id: 1,
      total_test_cases: 2,
      official_cases_evaluated: 2,
      official_cases_passed: 2,
      ai_cases_evaluated: 0,
      differential_cases_compared: 2,
      differential_agreements: 2,
      differential_mismatches: 0,
      compilation_errors: 0,
      runtime_errors: 0,
      timeouts: 0,
      overall_verdict: 'official_examples_passed',
      confidence_assessment: 'Passed all official examples.',
      baseline_report: null,
      optimized_report: null,
      case_evaluations: [],
      notes: [],
    },
  }

  beforeEach(() => {
    queryClient = new QueryClient({
      defaultOptions: {
        queries: { retry: false },
      },
    })
    vi.clearAllMocks()
    vi.mocked(problemApi.fetchProblem).mockResolvedValue(mockProblem)
    vi.mocked(solvesApi.getSolveJobStatus).mockResolvedValue(mockJobStatus)
  })

  // 1. Focus Code / Split View mode & 2. Collapsing and expanding problem statement
  it('toggles Focus Code and Split View mode in ProblemPage', async () => {
    render(
      <QueryClientProvider client={queryClient}>
        <BrowserRouter>
          <ProblemPage />
        </BrowserRouter>
      </QueryClientProvider>
    )

    // Initially problem statement is visible
    expect(await screen.findByText('Two Sum')).toBeInTheDocument()

    // Find "Focus code" button
    const focusButton = screen.getByTitle('Focus code and expand workbench')
    expect(focusButton).toBeInTheDocument()

    // Click to collapse problem statement
    fireEvent.click(focusButton)

    // Button should now offer to restore split view
    expect(screen.getByTitle('Restore problem split view')).toBeInTheDocument()
    expect(screen.getByText('Show problem statement')).toBeInTheDocument()

    // Click again to restore split view
    fireEvent.click(screen.getByTitle('Restore problem split view'))
    expect(screen.getByTitle('Focus code and expand workbench')).toBeInTheDocument()
  })

  it('toggles Focus Code and Split View mode in JobPage', async () => {
    render(
      <QueryClientProvider client={queryClient}>
        <BrowserRouter>
          <JobPage />
        </BrowserRouter>
      </QueryClientProvider>
    )

    expect(await screen.findByText(/test-job-1/)).toBeInTheDocument()
    const focusBtn = screen.getByTitle('Focus code and expand workbench')
    fireEvent.click(focusBtn)

    expect(screen.getByTitle('Restore problem split view')).toBeInTheDocument()
    fireEvent.click(screen.getByTitle('Restore problem split view'))
    expect(screen.getByTitle('Focus code and expand workbench')).toBeInTheDocument()
  })

  // 3. Side-by-side versus stacked code comparison & 4. Switching solutions
  it('switches between Optimized, Brute Force, and Side-by-Side with Split/Stacked layouts', () => {
    render(<SolutionWorkspace solutions={mockSolutions} />)

    // Default tab is Optimized
    expect(screen.getByText('Hash Map Lookup')).toBeInTheDocument()
    expect(screen.getByText(/Optimized hash map implementation/)).toBeInTheDocument()

    // Switch to Brute force
    const bruteForceTab = screen.getByRole('button', { name: 'Brute force' })
    fireEvent.click(bruteForceTab)
    expect(screen.getByText('Nested Loop Scan')).toBeInTheDocument()
    expect(screen.getByText(/Brute force implementation/)).toBeInTheDocument()

    // Switch to Side-by-side
    const comparisonTab = screen.getByRole('button', { name: 'Side-by-side' })
    fireEvent.click(comparisonTab)

    // Both should be in document
    expect(screen.getByText('Nested Loop Scan')).toBeInTheDocument()
    expect(screen.getByText('Hash Map Lookup')).toBeInTheDocument()

    // Test Split vs Stacked layout toggles
    const stackedBtn = screen.getByTitle('Stack editors vertically')
    const splitBtn = screen.getByTitle('Split editors into two columns')
    expect(stackedBtn).toBeInTheDocument()
    expect(splitBtn).toBeInTheDocument()

    fireEvent.click(stackedBtn)
    fireEvent.click(splitBtn)
  })

  // 5. Monaco Editor resize handling and word-wrap toggle
  it('handles word-wrap toggle and copy action in CodeViewer', async () => {
    const writeTextMock = vi.fn().mockResolvedValue(undefined)
    Object.assign(navigator, {
      clipboard: { writeText: writeTextMock },
    })

    render(
      <CodeViewer
        code="int x = 42;"
        title="Custom Solution"
      />
    )

    expect(screen.getByText('Custom Solution')).toBeInTheDocument()
    expect(screen.getByText('int x = 42;')).toBeInTheDocument()

    // Word wrap button
    const wrapBtn = screen.getByLabelText('Disable word wrap')
    fireEvent.click(wrapBtn)
    expect(screen.getByLabelText('Enable word wrap')).toBeInTheDocument()

    // Copy button
    const copyBtn = screen.getByLabelText('Copy code to clipboard')
    fireEvent.click(copyBtn)
    expect(writeTextMock).toHaveBeenCalledWith('int x = 42;')
    expect(await screen.findByText('Copied')).toBeInTheDocument()
  })

  // 6. Workspace navigation tabs in JobPage
  it('switches between Evaluation, Solutions, Execution, and Repairs workspace tabs in JobPage', async () => {
    render(
      <QueryClientProvider client={queryClient}>
        <BrowserRouter>
          <JobPage />
        </BrowserRouter>
      </QueryClientProvider>
    )

    expect(await screen.findByText(/test-job-1/)).toBeInTheDocument()

    // Click Solutions tab
    const solutionsTab = screen.getByRole('button', { name: /Solutions/i })
    fireEvent.click(solutionsTab)
    expect(screen.getByText('Hash Map Lookup')).toBeInTheDocument()

    // Click Execution tab
    const executionTab = screen.getByRole('button', { name: /Execution/i })
    fireEvent.click(executionTab)
    expect(screen.getByText('LangGraph Execution Trace')).toBeInTheDocument()

    // Click Repairs tab
    const repairsTab = screen.getByRole('button', { name: /Repairs/i })
    fireEvent.click(repairsTab)
    expect(screen.getByText('No Repair Needed')).toBeInTheDocument()

    // Click Evaluation tab
    const evalTab = screen.getByRole('button', { name: /Evaluation/i })
    fireEvent.click(evalTab)
    expect(screen.getByText('Ground truth passed')).toBeInTheDocument()
  })

  // 7. Loading and empty states across components
  it('renders loading and empty states cleanly across workspace components', () => {
    // SolutionWorkspace loading & empty
    const { rerender } = render(<SolutionWorkspace solutions={null} isLoading={true} />)
    expect(screen.getByText('Generating C++17 Solutions...')).toBeInTheDocument()

    rerender(<SolutionWorkspace solutions={null} isLoading={false} />)
    expect(screen.getByText('No solutions generated yet')).toBeInTheDocument()

    // TestResultsDashboard loading & empty
    rerender(<TestResultsDashboard evaluation={null} isLoading={true} />)
    expect(screen.getByText('Executing C++ Test Harnesses...')).toBeInTheDocument()

    rerender(<TestResultsDashboard evaluation={null} isLoading={false} />)
    expect(screen.getByText('No execution results')).toBeInTheDocument()

    // ReflectionHistoryView disabled state
    rerender(<ReflectionHistoryView repairHistory={[]} repairStatus="disabled" repairAttempts={0} />)
    expect(screen.getByText('Self-repair disabled')).toBeInTheDocument()
  })

  // 8. Gemini quota and service-unavailable error presentation & 9. Failed/skipped execution states
  it('renders Gemini quota exceeded error banner and skipped stages in WorkflowTimeline', () => {
    render(
      <WorkflowTimeline
        currentStage="finalize_result"
        status="failed"
        failedStage="generate_solutions"
        errorCategory="GEMINI_QUOTA_EXCEEDED"
        error="Resource exhausted: Daily free-tier Gemini API quota exceeded."
        hasProblem={true}
        hasSolutions={false}
        hasTests={false}
        hasEvaluation={false}
        events={[]}
      />
    )

    expect(screen.getByText('GEMINI_QUOTA_EXCEEDED')).toBeInTheDocument()
    expect(screen.getByText(/Resource exhausted: Daily free-tier Gemini API quota exceeded/)).toBeInTheDocument()
    expect(screen.getByText('1. Fetch Problem')).toBeInTheDocument()
    expect(screen.getByText('2. Generate Solutions')).toBeInTheDocument()
  })

  // 10. Responsive navigation behavior
  it('toggles mobile view between Problem Statement and Workbench View', async () => {
    render(
      <QueryClientProvider client={queryClient}>
        <BrowserRouter>
          <ProblemPage />
        </BrowserRouter>
      </QueryClientProvider>
    )

    expect(await screen.findByText('Two Sum')).toBeInTheDocument()

    const mobileProblemBtn = screen.getByRole('button', { name: 'Problem Statement' })
    const mobileWorkbenchBtn = screen.getByRole('button', { name: 'Workbench View' })

    expect(mobileProblemBtn).toBeInTheDocument()
    expect(mobileWorkbenchBtn).toBeInTheDocument()

    fireEvent.click(mobileWorkbenchBtn)
    fireEvent.click(mobileProblemBtn)
  })

  // 11. Compact feature cards verification
  it('renders compact engineering feature strip on ProblemDiscovery with concise technical descriptions', () => {
    render(
      <BrowserRouter>
        <ProblemDiscovery />
      </BrowserRouter>
    )

    // Verify all 3 compact titles
    expect(screen.getByText('Dual candidate synthesis')).toBeInTheDocument()
    expect(screen.getByText('Differential test harness')).toBeInTheDocument()
    expect(screen.getByText('Iterative self-repair')).toBeInTheDocument()

    // Verify concise, accurate descriptions
    expect(screen.getByText('Brute-force and optimized C++17 solutions.')).toBeInTheDocument()
    expect(screen.getByText('Compile, execute, and compare test results.')).toBeInTheDocument()
    expect(screen.getByText('Diagnose failures and attempt bounded repairs.')).toBeInTheDocument()
  })

  // 12. Responsive comparison tab on all viewports
  it('renders responsive comparison tab in SolutionWorkspace', () => {
    render(<SolutionWorkspace solutions={mockSolutions} />)

    const sideBySideBtn = screen.getByRole('button', { name: 'Side-by-side' })
    expect(sideBySideBtn).toBeInTheDocument()
    expect(sideBySideBtn).not.toHaveClass('hidden')

    // Click to view comparison
    fireEvent.click(sideBySideBtn)
    expect(screen.getByRole('button', { name: 'Split' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Stacked' })).toBeInTheDocument()
  })

  // 13. Randomized Benchmark Problems Pool & Difficulty Distribution
  it('selects exactly 6 unique problems with 2 Easy, 3 Medium, and 1 Hard distribution', () => {
    const selected = selectRandomBenchmarkProblems(VERIFIED_BENCHMARK_POOL)
    expect(selected).toHaveLength(6)

    // Verify all IDs are unique
    const uniqueIds = new Set(selected.map((p) => p.id))
    expect(uniqueIds.size).toBe(6)

    // Verify difficulty distribution: exactly 2 Easy, 3 Medium, 1 Hard
    const easyCount = selected.filter((p) => p.difficulty === 'Easy').length
    const mediumCount = selected.filter((p) => p.difficulty === 'Medium').length
    const hardCount = selected.filter((p) => p.difficulty === 'Hard').length

    expect(easyCount).toBe(2)
    expect(mediumCount).toBe(3)
    expect(hardCount).toBe(1)

    // Verify each problem has valid attributes
    selected.forEach((p) => {
      expect(p.id).toBeGreaterThan(0)
      expect(p.title.length).toBeGreaterThan(0)
      expect(p.tags.length).toBeGreaterThan(0)
    })
  })

  it('generates different valid problem selections across separate page visits/refreshes', () => {
    // Run multiple selections and verify pool diversity
    const run1 = selectRandomBenchmarkProblems(VERIFIED_BENCHMARK_POOL)
    const run2 = selectRandomBenchmarkProblems(VERIFIED_BENCHMARK_POOL)
    const run3 = selectRandomBenchmarkProblems(VERIFIED_BENCHMARK_POOL)

    expect(run1).toHaveLength(6)
    expect(run2).toHaveLength(6)
    expect(run3).toHaveLength(6)

    // Across runs, not all IDs should be identical (statistically overwhelming probability)
    const run1Key = run1.map((p) => p.id).join(',')
    const run2Key = run2.map((p) => p.id).join(',')
    const run3Key = run3.map((p) => p.id).join(',')

    const uniqueRuns = new Set([run1Key, run2Key, run3Key])
    expect(uniqueRuns.size).toBeGreaterThan(1)
  })

  // 14. Finite Non-Circular Carousel & Boundary Handling
  it('renders finite carousel with exactly 6 real cards and zero duplicate clones in DOM', () => {
    const { container } = render(
      <BrowserRouter>
        <ProblemDiscovery />
      </BrowserRouter>
    )

    const viewport = container.querySelector('.benchmark-carousel-viewport')
    const track = container.querySelector('.benchmark-carousel-track')
    expect(viewport).toBeInTheDocument()
    expect(track).toBeInTheDocument()

    // Exactly 6 cards are rendered in the carousel track
    const allCards = track?.children
    expect(allCards).toHaveLength(6)

    // Exactly 6 interactive buttons registered in the accessibility tree
    const interactiveCards = screen.getAllByRole('button', { name: /^Open benchmark problem #/i })
    expect(interactiveCards).toHaveLength(6)

    // Verify ZERO cloned buffer cards exist
    const clonedCards = container.querySelectorAll('.benchmark-carousel-track [role="presentation"]')
    expect(clonedCards).toHaveLength(0)

    // Confirm Pause/Resume button is not present
    expect(screen.queryByRole('button', { name: /pause benchmark carousel/i })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /resume benchmark carousel/i })).not.toBeInTheDocument()
  })

  it('keeps selected problems stable throughout carousel navigation', () => {
    render(
      <BrowserRouter>
        <ProblemDiscovery />
      </BrowserRouter>
    )

    const initialCards = screen.getAllByRole('button', { name: /^Open benchmark problem #/i })
    const initialTitles = initialCards.map((c) => c.textContent)

    const nextBtn = screen.getByRole('button', { name: /next benchmark problem/i })
    fireEvent.click(nextBtn)

    const afterCards = screen.getAllByRole('button', { name: /^Open benchmark problem #/i })
    const afterTitles = afterCards.map((c) => c.textContent)

    // Titles and problem set remain identical (no reshuffling during transitions)
    expect(afterTitles).toEqual(initialTitles)
  })

  it('enforces finite non-circular boundaries: disables Previous at start and Next at end without wraparound', () => {
    render(
      <BrowserRouter>
        <ProblemDiscovery />
      </BrowserRouter>
    )

    const prevBtn = screen.getByRole('button', { name: /previous benchmark problem/i })
    const nextBtn = screen.getByRole('button', { name: /next benchmark problem/i })

    // At initial position (index 0): Previous is disabled, Next is enabled
    expect(prevBtn).toBeDisabled()
    expect(prevBtn).toHaveAttribute('aria-disabled', 'true')
    expect(nextBtn).not.toBeDisabled()

    // Clicking disabled Previous does NOT wrap to Problem 6 (no 1 -> 6 wrap)
    fireEvent.click(prevBtn)
    expect(prevBtn).toBeDisabled()

    // Step through to the end (at most 5 steps)
    for (let i = 0; i < 6; i++) {
      if (!nextBtn.hasAttribute('disabled')) {
        fireEvent.click(nextBtn)
      }
    }

    // At the end: Next is disabled, Previous is enabled
    expect(nextBtn).toBeDisabled()
    expect(nextBtn).toHaveAttribute('aria-disabled', 'true')
    expect(prevBtn).not.toBeDisabled()

    // Clicking disabled Next does NOT wrap back to Problem 1 (no 6 -> 1 wrap)
    fireEvent.click(nextBtn)
    expect(nextBtn).toBeDisabled()

    // Clicking Previous steps back from the end
    fireEvent.click(prevBtn)
    expect(nextBtn).not.toBeDisabled()
  })

  it('supports keyboard Enter/Space and click navigation on benchmark carousel cards', () => {
    render(
      <BrowserRouter>
        <ProblemDiscovery />
      </BrowserRouter>
    )

    const cards = screen.getAllByRole('button', { name: /^Open benchmark problem #/i })
    const firstCard = cards[0]
    expect(firstCard).toBeInTheDocument()

    // Test keyboard activation with Space
    fireEvent.keyDown(firstCard, { key: ' ' })
    // Test keyboard activation with Enter
    fireEvent.keyDown(firstCard, { key: 'Enter' })
    // Test click
    fireEvent.click(firstCard)
  })

  it('supports hover highlighting on benchmark cards', () => {
    render(
      <BrowserRouter>
        <ProblemDiscovery />
      </BrowserRouter>
    )

    const cards = screen.getAllByRole('button', { name: /^Open benchmark problem #/i })
    const firstCard = cards[0]

    fireEvent.mouseEnter(firstCard)
    expect(firstCard).toHaveClass('border-action')
    expect(firstCard).toHaveClass('bg-surface-hover')

    fireEvent.mouseLeave(firstCard)
  })

  it('defines prefers-reduced-motion and step carousel rules in stylesheet', async () => {
    const fs = await import('fs')
    const path = await import('path')
    const cssPath = path.resolve(__dirname, '../index.css')
    const cssContent = fs.readFileSync(cssPath, 'utf-8')

    expect(cssContent).toContain('.benchmark-carousel-track')
    expect(cssContent).toContain('.benchmark-carousel-viewport')
    expect(cssContent).toContain('prefers-reduced-motion: reduce')
    expect(cssContent).toMatch(/\.benchmark-carousel-track\s*\{[^}]*transition:\s*none\s*!important/)
  })
})
