import React, { useState, useEffect } from 'react'
import { useParams, Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { fetchProblem } from '../api/problems'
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
import { Card } from '../components/ui/Card'
import {
  Play,
  RotateCcw,
  Sparkles,
  ArrowLeft,
  Activity,
  CheckCircle,
  FileText,
  Code2,
  Sliders,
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
    isConnected,
    isCompleted: isSseCompleted,
    error: sseError,
  } = useSolveEvents(activeJobId, {
    enabled: Boolean(activeJobId),
    onJobFinished: () => {
      refetchJobStatus()
    },
  })

  // 4. Mutation to create a solve job
  const solveMutation = useMutation({
    mutationFn: () => createSolveJob(problemId, maxRepairs),
    onSuccess: (data) => {
      setSubmissionError(null)
      setActiveJobId(data.job_id)
      setActiveRightTab('workflow')
      queryClient.invalidateQueries({ queryKey: ['solveJob', data.job_id] })
    },
    onError: (err: any) => {
      setSubmissionError(err.message || 'Failed to submit solve job.')
    },
  })

  const isJobRunning =
    solveMutation.isPending ||
    (jobStatus && (jobStatus.status === 'pending' || jobStatus.status === 'running'))

  // Switch tab automatically to results when finished
  useEffect(() => {
    if (jobStatus?.status === 'completed') {
      setActiveRightTab('results')
    }
  }, [jobStatus?.status])

  if (isNaN(problemId) || problemId <= 0) {
    return (
      <div className="max-w-2xl mx-auto py-12 px-4 text-center space-y-4">
        <h2 className="text-xl font-bold text-rose-400">Invalid Problem ID</h2>
        <p className="text-sm text-[#94A3B8]">
          Problem ID must be a positive integer.
        </p>
        <Link to="/" className="inline-block">
          <Button variant="secondary">Back to Problems</Button>
        </Link>
      </div>
    )
  }

  if (isProblemLoading) {
    return (
      <div className="max-w-7xl mx-auto px-4 py-8 space-y-6">
        <div className="flex items-center gap-4">
          <Skeleton width="120px" height="32px" />
          <Skeleton width="240px" height="32px" />
        </div>
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <Skeleton height="500px" />
          <Skeleton height="500px" />
        </div>
      </div>
    )
  }

  if (problemError || !problem) {
    return (
      <div className="max-w-2xl mx-auto py-12 px-4 text-center space-y-4">
        <h2 className="text-xl font-bold text-rose-400">Problem Not Found</h2>
        <p className="text-sm text-[#94A3B8]">
          {(problemError as any)?.message ||
            `Could not load problem #${problemId}. Verify the problem number or check your internet connection.`}
        </p>
        <div className="flex items-center justify-center gap-3">
          <Button variant="outline" onClick={() => refetchProblem()}>
            Retry
          </Button>
          <Link to="/">
            <Button variant="secondary">Browse Problems</Button>
          </Link>
        </div>
      </div>
    )
  }

  return (
    <div className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-6 space-y-6">
      {/* Top Breadcrumb & Control Bar */}
      <div className="flex flex-wrap items-center justify-between gap-4 p-3 bg-[#111821] border border-[#263341] rounded-xl shadow-sm">
        <div className="flex items-center gap-3">
          <Link
            to="/"
            className="flex items-center gap-1.5 text-xs text-[#94A3B8] hover:text-[#38BDF8] transition-colors"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            <span>Problem Discovery</span>
          </Link>
          <span className="text-[#263341]">/</span>
          <span className="text-xs font-mono font-bold text-[#38BDF8]">
            #{problem.problem_id} {problem.title}
          </span>
        </div>

        {/* Solve Job Actions & Repair Budget */}
        <div className="flex flex-wrap items-center gap-3">
          <div className="flex items-center gap-2 text-xs text-[#94A3B8]">
            <Sliders className="w-3.5 h-3.5 text-[#38BDF8]" />
            <span className="hidden sm:inline">Repair Budget:</span>
            <select
              value={maxRepairs}
              onChange={(e) => setMaxRepairs(parseInt(e.target.value, 10))}
              disabled={Boolean(isJobRunning)}
              className="bg-[#17212B] border border-[#263341] text-[#E5E7EB] text-xs rounded px-2 py-1 focus:outline-none focus:border-[#38BDF8]"
            >
              <option value={3}>3 Attempts (Default)</option>
              <option value={2}>2 Attempts</option>
              <option value={1}>1 Attempt</option>
              <option value={0}>0 (No Reflection)</option>
            </select>
          </div>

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
          title="Cannot Start Solve Job"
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

      {/* Main Two-Column Split Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left Column: Problem Statement (5 cols on lg) */}
        <div className="lg:col-span-5 bg-[#111821] border border-[#263341] rounded-xl p-5 shadow-sm max-h-[85vh] overflow-y-auto">
          <ProblemStatement problem={problem} />
        </div>

        {/* Right Column: Reasoning & Solution Workspace (7 cols on lg) */}
        <div className="lg:col-span-7 space-y-4">
          {/* Workspace Tabs Header */}
          <div className="flex items-center justify-between border-b border-[#263341] pb-2">
            <div className="flex items-center gap-1 p-1 bg-[#111821] border border-[#263341] rounded-lg">
              <button
                onClick={() => setActiveRightTab('solutions')}
                className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium transition-colors cursor-pointer ${
                  activeRightTab === 'solutions'
                    ? 'bg-[#38BDF8] text-[#0B0F14] font-semibold'
                    : 'text-[#94A3B8] hover:text-[#E5E7EB]'
                }`}
              >
                <Code2 className="w-3.5 h-3.5" />
                <span>Solutions</span>
              </button>

              <button
                onClick={() => setActiveRightTab('workflow')}
                className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium transition-colors cursor-pointer ${
                  activeRightTab === 'workflow'
                    ? 'bg-[#38BDF8] text-[#0B0F14] font-semibold'
                    : 'text-[#94A3B8] hover:text-[#E5E7EB]'
                }`}
              >
                <Activity className="w-3.5 h-3.5" />
                <span>Workflow</span>
                {isJobRunning && (
                  <span className="w-2 h-2 rounded-full bg-sky-400 animate-ping ml-0.5" />
                )}
              </button>

              <button
                onClick={() => setActiveRightTab('results')}
                className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium transition-colors cursor-pointer ${
                  activeRightTab === 'results'
                    ? 'bg-[#38BDF8] text-[#0B0F14] font-semibold'
                    : 'text-[#94A3B8] hover:text-[#E5E7EB]'
                }`}
              >
                <CheckCircle className="w-3.5 h-3.5" />
                <span>Evaluation</span>
                {jobStatus?.evaluation && (
                  <span className="text-[10px] px-1.5 py-0.2 rounded-full bg-[#17212B] text-emerald-400 font-mono">
                    {jobStatus.evaluation.official_cases_passed}/{jobStatus.evaluation.official_cases_evaluated}
                  </span>
                )}
              </button>

              <button
                onClick={() => setActiveRightTab('reflection')}
                className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium transition-colors cursor-pointer ${
                  activeRightTab === 'reflection'
                    ? 'bg-[#38BDF8] text-[#0B0F14] font-semibold'
                    : 'text-[#94A3B8] hover:text-[#E5E7EB]'
                }`}
              >
                <RotateCcw className="w-3.5 h-3.5" />
                <span>Reflection ({jobStatus?.repair_attempts ?? 0})</span>
              </button>
            </div>
          </div>

          {/* Active Tab Panel Rendering */}
          <div>
            {activeRightTab === 'solutions' && (
              <SolutionWorkspace
                solutions={jobStatus?.solutions ?? null}
                isLoading={Boolean(isJobRunning && !jobStatus?.solutions)}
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
