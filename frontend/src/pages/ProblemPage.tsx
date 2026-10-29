import React, { useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { fetchProblem } from '../api/problems'
import { LeetForgeApiError } from '../api/client'
import { createSolveJob, getSolveJobStatus } from '../api/solves'
import { useSolveEvents } from '../hooks/useSolveEvents'
import { ProblemStatement } from '../components/problems/ProblemStatement'
import { SolutionWorkspace } from '../components/solutions/SolutionWorkspace'
import { WorkflowTimeline } from '../components/workflow/WorkflowTimeline'
import { TestResultsDashboard } from '../components/execution/TestResultsDashboard'
import { ReflectionHistoryView } from '../components/execution/ReflectionHistoryView'
import { Button } from '../components/ui/Button'
import { Alert } from '../components/ui/Alert'
import { Skeleton } from '../components/ui/Skeleton'
import {
  RotateCcw,
  Sparkles,
  ArrowLeft,
  Activity,
  CheckCircle,
  Code2,
  Sliders,
  PanelLeftClose,
  PanelLeftOpen,
} from 'lucide-react'
import type { SolveJobStatusResponse } from '../api/types'

type RightTab = 'solutions' | 'workflow' | 'results' | 'reflection'

export const ProblemPage: React.FC = () => {
  const { id } = useParams<{ id: string }>()
  const problemId = parseInt(id || '', 10)
  const queryClient = useQueryClient()

  const [activeJobId, setActiveJobId] = useState<string | null>(null)
  const [maxRepairs, setMaxRepairs] = useState<number>(3)
  const [activeRightTab, setActiveRightTab] = useState<RightTab>('solutions')
  const [mobileView, setMobileView] = useState<'problem' | 'workbench'>('problem')
  const [isProblemCollapsed, setIsProblemCollapsed] = useState<boolean>(false)
  const [submissionError, setSubmissionError] = useState<string | null>(null)

  // 1. Fetch Problem Details
  const {
    data: problem,
    isLoading: isProblemLoading,
    error: problemError,
    refetch: refetchProblem,
  } = useQuery({
    queryKey: ['problem', problemId],
    queryFn: () => fetchProblem(problemId),
    enabled: !isNaN(problemId) && problemId > 0,
    retry: 1,
  })

  // 2. Poll Active Job Status
  const {
    data: jobStatus,
    refetch: refetchJobStatus,
  } = useQuery<SolveJobStatusResponse>({
    queryKey: ['solveJob', activeJobId],
    queryFn: () => getSolveJobStatus(activeJobId!),
    enabled: Boolean(activeJobId),
    refetchInterval: (query) => {
      const current = query.state.data?.status
      if (current === 'completed' || current === 'failed' || current === 'unsupported' || current === 'inconclusive') {
        return false
      }
      return 2000
    },
  })

  // 3. Connect to SSE Events
  const {
    events,
    error: sseError,
  } = useSolveEvents(activeJobId, {
    enabled: Boolean(activeJobId),
    onJobFinished: () => {
      refetchJobStatus()
      setActiveRightTab('results')
    },
  })

  // 4. Mutation to create a solve job
  const solveMutation = useMutation({
    mutationFn: () => createSolveJob(problemId, maxRepairs),
    onSuccess: (data) => {
      setSubmissionError(null)
      setActiveJobId(data.job_id)
      setActiveRightTab('workflow')
      setMobileView('workbench')
      queryClient.invalidateQueries({ queryKey: ['solveJob', data.job_id] })
    },
    onError: (err: any) => {
      setSubmissionError(err.message || 'Failed to submit solve job.')
    },
  })

  const isJobRunning =
    solveMutation.isPending ||
    (jobStatus && (jobStatus.status === 'pending' || jobStatus.status === 'running'))

  if (isNaN(problemId) || problemId <= 0) {
    return (
      <div className="max-w-2xl mx-auto py-12 px-4 text-center space-y-4">
        <h2 className="text-xl font-semibold text-failure">Invalid Problem ID</h2>
        <p className="text-sm text-muted">
          Problem ID must be a positive integer.
        </p>
        <Link to="/" className="inline-block">
          <Button variant="secondary">Back to problems</Button>
        </Link>
      </div>
    )
  }

  if (isProblemLoading) {
    return (
      <div className="flex-1 max-w-7xl w-full mx-auto px-3 sm:px-6 lg:px-8 py-5 space-y-4 sm:space-y-5">
        {/* Top Breadcrumb & Control Bar Skeleton (Matches exact 52px height) */}
        <div className="flex flex-wrap items-center justify-between gap-3 sm:gap-4 p-2.5 sm:p-3 bg-surface border border-divider rounded-lg min-h-[52px]">
          <div className="flex items-center gap-2.5">
            <Skeleton width="110px" height="18px" />
            <span className="text-divider">/</span>
            <Skeleton width="140px" height="18px" />
          </div>
          <div className="flex items-center gap-3">
            <Skeleton width="130px" height="28px" />
            <Skeleton width="90px" height="28px" />
            <Skeleton width="115px" height="28px" />
          </div>
        </div>

        {/* Mobile View Toggle Skeleton (visible < lg to eliminate mobile shift) */}
        <div className="lg:hidden flex items-center p-1 bg-surface border border-divider rounded-lg">
          <Skeleton height="32px" className="flex-1 mr-1" />
          <Skeleton height="32px" className="flex-1 ml-1" />
        </div>

        {/* Main Workspace Split Skeleton */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
          {/* Left Column: Problem Statement Skeleton */}
          <div className="lg:col-span-5 xl:col-span-4 bg-surface border border-divider rounded-lg p-5 space-y-4 min-h-[550px]">
            <div className="flex items-center justify-between">
              <Skeleton width="60%" height="28px" />
              <Skeleton width="60px" height="22px" />
            </div>
            <div className="flex gap-2 pt-1">
              <Skeleton width="65px" height="20px" />
              <Skeleton width="80px" height="20px" />
            </div>
            <div className="space-y-2 pt-3 border-t border-divider">
              <Skeleton height="14px" width="100%" />
              <Skeleton height="14px" width="92%" />
              <Skeleton height="14px" width="96%" />
              <Skeleton height="14px" width="80%" />
            </div>
            <div className="p-3 bg-canvas border border-divider rounded space-y-2 mt-4">
              <Skeleton height="14px" width="30%" />
              <Skeleton height="14px" width="85%" />
              <Skeleton height="14px" width="60%" />
            </div>
          </div>

          {/* Right Column: Workbench Skeleton */}
          <div className="lg:col-span-7 xl:col-span-8 space-y-4">
            <div className="flex items-center gap-1 p-0.5 bg-canvas border border-divider rounded-lg w-fit">
              <Skeleton width="80px" height="28px" className="rounded" />
              <Skeleton width="80px" height="28px" className="rounded" />
              <Skeleton width="85px" height="28px" className="rounded" />
              <Skeleton width="85px" height="28px" className="rounded" />
            </div>
            <div className="bg-surface border border-divider rounded-lg p-4 space-y-4 min-h-[460px]">
              <div className="flex items-center justify-between">
                <Skeleton width="180px" height="24px" />
                <Skeleton width="100px" height="24px" />
              </div>
              <Skeleton height="380px" width="100%" />
            </div>
          </div>
        </div>
      </div>
    )
  }

  if (problemError || !problem) {
    const apiError = problemError as LeetForgeApiError | undefined
    const status = apiError?.status
    const errorMsg = apiError?.message || ''

    let errorHeading = 'Error Loading Problem'
    let errorDescription =
      errorMsg ||
      `Could not load problem #${problemId}. Verify the problem number or check your backend connection.`

    if (status === 404 || errorMsg.toLowerCase().includes('not found')) {
      errorHeading = 'Problem Not Found'
      if (!errorMsg) {
        errorDescription = `Problem #${problemId} was not found on LeetCode. Verify the problem number and try again.`
      }
    } else if (
      status === 403 ||
      errorMsg.toLowerCase().includes('premium') ||
      errorMsg.toLowerCase().includes('restricted')
    ) {
      errorHeading = 'Premium-Only Problem'
      if (!errorMsg) {
        errorDescription = `Problem #${problemId} is restricted to LeetCode Premium subscribers and cannot be retrieved.`
      }
    } else if (
      status === 0 ||
      errorMsg.toLowerCase().includes('network connection failed') ||
      errorMsg.toLowerCase().includes('failed to fetch')
    ) {
      errorHeading = 'Backend Unavailable'
      errorDescription = `Could not connect to the LeetForge backend. Ensure the server is running on 127.0.0.1:8000.`
    } else if (
      status === 429 ||
      status === 502 ||
      status === 503 ||
      status === 504 ||
      errorMsg.toLowerCase().includes('rate limit') ||
      errorMsg.toLowerCase().includes('unavailable') ||
      errorMsg.toLowerCase().includes('timed out')
    ) {
      errorHeading =
        status === 429 ? 'LeetCode Rate Limit Exceeded' : 'LeetCode Service Unavailable'
      if (!errorMsg) {
        errorDescription = `LeetCode servers are currently unavailable or rate limiting requests. Please try again shortly.`
      }
    }

    return (
      <div className="max-w-2xl mx-auto py-12 px-4 text-center space-y-4">
        <h2 className="text-xl font-semibold text-failure">{errorHeading}</h2>
        <p className="text-sm text-muted">{errorDescription}</p>
        <div className="flex items-center justify-center gap-3">
          <Button variant="outline" onClick={() => refetchProblem()}>
            Retry
          </Button>
          <Link to="/">
            <Button variant="secondary">Browse problems</Button>
          </Link>
        </div>
      </div>
    )
  }

  return (
    <div className="flex-1 max-w-7xl w-full mx-auto px-3 sm:px-6 lg:px-8 py-5 space-y-4 sm:space-y-5">
      {/* Top Breadcrumb & Control Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 sm:gap-4 p-2.5 sm:p-3 bg-surface border border-divider rounded-lg">
        <div className="flex items-center gap-2.5">
          <Link
            to="/"
            className="flex items-center gap-1.5 text-xs text-muted hover:text-action transition-colors"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            <span>Problem Discovery</span>
          </Link>
          <span className="text-divider">/</span>
          <span className="text-xs font-mono font-semibold text-action">
            #{problem.problem_id} {problem.title}
          </span>
        </div>

        {/* Solve Job Actions & Repair Budget */}
        <div className="flex flex-wrap items-center gap-3">
          <div className="flex items-center gap-2 text-xs text-muted">
            <Sliders className="w-3.5 h-3.5 text-action" />
            <span className="hidden sm:inline">Repair budget:</span>
            <select
              value={maxRepairs}
              onChange={(e) => setMaxRepairs(parseInt(e.target.value, 10))}
              disabled={Boolean(isJobRunning)}
              className="bg-canvas border border-divider text-text text-xs rounded px-2 py-1 font-mono focus-visible:outline-none focus-visible:border-action"
            >
              <option value={3}>3 attempts (Default)</option>
              <option value={2}>2 attempts</option>
              <option value={1}>1 attempt</option>
              <option value={0}>0 (No reflection)</option>
            </select>
          </div>

          <Button
            variant="outline"
            size="md"
            onClick={() => setIsProblemCollapsed((prev) => !prev)}
            className="hidden lg:flex items-center gap-1.5 text-xs font-mono"
            title={isProblemCollapsed ? 'Restore problem split view' : 'Focus code and expand workbench'}
          >
            {isProblemCollapsed ? (
              <>
                <PanelLeftOpen className="w-3.5 h-3.5 text-action" />
                <span>Split view</span>
              </>
            ) : (
              <>
                <PanelLeftClose className="w-3.5 h-3.5 text-action" />
                <span>Focus code</span>
              </>
            )}
          </Button>

          <Button
            variant="primary"
            size="md"
            isLoading={Boolean(isJobRunning)}
            onClick={() => solveMutation.mutate()}
            leftIcon={<Sparkles className="w-4 h-4" />}
          >
            {isJobRunning ? 'Solving with AI...' : 'Solve with AI'}
          </Button>
        </div>
      </div>

      {/* Submission Error Banner */}
      {submissionError && (
        <Alert
          variant={submissionError.includes('disabled') ? 'security' : 'error'}
          title="Cannot start solve job"
          action={
            <Button
              variant="outline"
              size="sm"
              onClick={() => setSubmissionError(null)}
            >
              Dismiss
            </Button>
          }
        >
          {submissionError}
        </Alert>
      )}

      {/* Mobile View Toggle (hidden on desktop lg+) */}
      <div className="lg:hidden flex items-center p-1 bg-surface border border-divider rounded-lg">
        <button
          onClick={() => setMobileView('problem')}
          className={`flex-1 py-1.5 text-xs font-medium rounded transition-colors ${
            mobileView === 'problem'
              ? 'bg-surface text-action font-semibold border border-divider shadow-xs'
              : 'text-muted hover:text-text'
          }`}
        >
          Problem Statement
        </button>
        <button
          onClick={() => setMobileView('workbench')}
          className={`flex-1 py-1.5 text-xs font-medium rounded transition-colors ${
            mobileView === 'workbench'
              ? 'bg-surface text-action font-semibold border border-divider shadow-xs'
              : 'text-muted hover:text-text'
          }`}
        >
          Workbench View
        </button>
      </div>

      {/* Main Workbench Layout (Optimized Asymmetric Split: ~35-40% problem / ~60-65% execution, or 100% focused) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
        {/* Left Column: Problem Statement */}
        {!isProblemCollapsed && (
          <div
            className={`lg:col-span-5 xl:col-span-4 bg-surface border border-divider rounded-lg p-5 max-h-[calc(100vh-140px)] sticky top-18 overflow-y-auto ${
              mobileView === 'problem' ? 'block' : 'hidden lg:block'
            }`}
          >
            <ProblemStatement problem={problem} />
          </div>
        )}

        {/* Right Column: Reasoning & Solution Workspace */}
        <div
          className={`${
            isProblemCollapsed
              ? 'lg:col-span-12'
              : 'lg:col-span-7 xl:col-span-8'
          } space-y-4 ${
            mobileView === 'workbench' ? 'block' : 'hidden lg:block'
          }`}
        >
          {/* Workspace Tabs Header */}
          <div className="flex flex-wrap items-center justify-between border-b border-divider pb-2 gap-2">
            <div className="flex items-center gap-1 p-0.5 bg-canvas border border-divider rounded-lg overflow-x-auto scrollbar-none max-w-full">
              <button
                onClick={() => setActiveRightTab('solutions')}
                className={`flex items-center gap-1.5 px-2.5 sm:px-3 py-1.5 rounded text-xs font-medium transition-colors cursor-pointer shrink-0 whitespace-nowrap ${
                  activeRightTab === 'solutions'
                    ? 'bg-surface text-action font-semibold border border-divider shadow-xs'
                    : 'text-muted hover:text-text hover:bg-surface/50'
                }`}
              >
                <Code2 className="w-3.5 h-3.5" />
                <span>Solutions</span>
              </button>

              <button
                onClick={() => setActiveRightTab('workflow')}
                className={`flex items-center gap-1.5 px-2.5 sm:px-3 py-1.5 rounded text-xs font-medium transition-colors cursor-pointer shrink-0 whitespace-nowrap ${
                  activeRightTab === 'workflow'
                    ? 'bg-surface text-action font-semibold border border-divider shadow-xs'
                    : 'text-muted hover:text-text hover:bg-surface/50'
                }`}
              >
                <Activity className="w-3.5 h-3.5" />
                <span>Execution</span>
                {isJobRunning && (
                  <span className="w-1.5 h-1.5 rounded-full bg-attention animate-pulse" />
                )}
              </button>

              <button
                onClick={() => setActiveRightTab('results')}
                className={`flex items-center gap-1.5 px-2.5 sm:px-3 py-1.5 rounded text-xs font-medium transition-colors cursor-pointer shrink-0 whitespace-nowrap ${
                  activeRightTab === 'results'
                    ? 'bg-surface text-action font-semibold border border-divider shadow-xs'
                    : 'text-muted hover:text-text hover:bg-surface/50'
                }`}
              >
                <CheckCircle className="w-3.5 h-3.5" />
                <span>Evaluation</span>
                {jobStatus?.evaluation && (
                  <span className="text-[10px] px-1.5 py-0.2 rounded bg-canvas text-success font-mono border border-divider">
                    {jobStatus.evaluation.official_cases_passed}/{jobStatus.evaluation.official_cases_evaluated}
                  </span>
                )}
              </button>

              <button
                onClick={() => setActiveRightTab('reflection')}
                className={`flex items-center gap-1.5 px-2.5 sm:px-3 py-1.5 rounded text-xs font-medium transition-colors cursor-pointer shrink-0 whitespace-nowrap ${
                  activeRightTab === 'reflection'
                    ? 'bg-surface text-action font-semibold border border-divider shadow-xs'
                    : 'text-muted hover:text-text hover:bg-surface/50'
                }`}
              >
                <RotateCcw className="w-3.5 h-3.5" />
                <span>Repairs ({jobStatus?.repair_attempts ?? 0})</span>
              </button>
            </div>

            {isProblemCollapsed && (
              <button
                onClick={() => setIsProblemCollapsed(false)}
                className="hidden lg:flex items-center gap-1.5 text-xs text-action hover:text-text transition-colors cursor-pointer font-mono px-2 py-1 rounded bg-surface border border-divider"
              >
                <PanelLeftOpen className="w-3.5 h-3.5" />
                <span>Show problem statement</span>
              </button>
            )}
          </div>

          {/* Active Tab Panel Rendering */}
          <div>
            {activeRightTab === 'solutions' && (
              <SolutionWorkspace
                solutions={jobStatus?.solutions ?? null}
                isLoading={Boolean(isJobRunning && !jobStatus?.solutions)}
                isProblemCollapsed={isProblemCollapsed}
              />
            )}

            {activeRightTab === 'workflow' && (
              <WorkflowTimeline
                currentStage={jobStatus?.current_stage ?? 'pending'}
                status={jobStatus?.status ?? 'pending'}
                events={events}
                repairAttempts={jobStatus?.repair_attempts ?? 0}
                repairHistory={jobStatus?.repair_history ?? []}
                error={jobStatus?.error ?? sseError}
                errorCategory={jobStatus?.error_category ?? null}
                failedStage={jobStatus?.failed_stage ?? null}
                hasProblem={Boolean(jobStatus?.problem)}
                hasSolutions={Boolean(jobStatus?.solutions)}
                hasTests={Boolean(jobStatus?.test_generation)}
                hasEvaluation={Boolean(jobStatus?.evaluation)}
              />
            )}

            {activeRightTab === 'results' && (
              <TestResultsDashboard
                evaluation={jobStatus?.evaluation ?? null}
                isLoading={Boolean(isJobRunning && !jobStatus?.evaluation)}
              />
            )}

            {activeRightTab === 'reflection' && (
              <ReflectionHistoryView
                repairHistory={jobStatus?.repair_history ?? []}
                repairStatus={jobStatus?.repair_status ?? 'not_needed'}
                repairAttempts={jobStatus?.repair_attempts ?? 0}
              />
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
