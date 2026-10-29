import React, { useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { getSolveJobStatus } from '../api/solves'
import { useSolveEvents } from '../hooks/useSolveEvents'
import { ProblemStatement } from '../components/problems/ProblemStatement'
import { SolutionWorkspace } from '../components/solutions/SolutionWorkspace'
import { WorkflowTimeline } from '../components/workflow/WorkflowTimeline'
import { TestResultsDashboard } from '../components/execution/TestResultsDashboard'
import { ReflectionHistoryView } from '../components/execution/ReflectionHistoryView'
import { Button } from '../components/ui/Button'
import { Skeleton } from '../components/ui/Skeleton'
import { Badge } from '../components/ui/Badge'
import {
  ArrowLeft,
  Code2,
  Activity,
  CheckCircle,
  RotateCcw,
  PanelLeftClose,
  PanelLeftOpen,
} from 'lucide-react'

type RightTab = 'solutions' | 'workflow' | 'results' | 'reflection'

export const JobPage: React.FC = () => {
  const { jobId } = useParams<{ jobId: string }>()
  const [activeRightTab, setActiveRightTab] = useState<RightTab>('results')
  const [mobileView, setMobileView] = useState<'problem' | 'workbench'>('workbench')
  const [isProblemCollapsed, setIsProblemCollapsed] = useState<boolean>(false)

  const {
    data: jobStatus,
    isLoading,
    error,
    refetch,
  } = useQuery({
    queryKey: ['solveJob', jobId],
    queryFn: () => getSolveJobStatus(jobId || ''),
    enabled: Boolean(jobId),
    refetchInterval: (query) => {
      const current = query.state.data?.status
      if (
        current === 'completed' ||
        current === 'failed' ||
        current === 'unsupported' ||
        current === 'inconclusive'
      ) {
        return false
      }
      return 2000
    },
  })

  const { events, error: sseError } = useSolveEvents(jobId, {
    enabled: Boolean(jobId),
    onJobFinished: () => refetch(),
  })

  if (isLoading) {
    return (
      <div className="max-w-7xl mx-auto px-4 py-8 space-y-6">
        <Skeleton width="200px" height="32px" />
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <div className="lg:col-span-5"><Skeleton height="500px" /></div>
          <div className="lg:col-span-7"><Skeleton height="500px" /></div>
        </div>
      </div>
    )
  }

  if (error || !jobStatus) {
    return (
      <div className="max-w-2xl mx-auto py-12 px-4 text-center space-y-4">
        <h2 className="text-xl font-semibold text-failure">Job Not Found</h2>
        <p className="text-sm text-muted">
          {(error as any)?.message ||
            `Job ${jobId} could not be retrieved. In-memory jobs are retained only while the backend server process is running.`}
        </p>
        <Link to="/">
          <Button variant="secondary">Back to problems</Button>
        </Link>
      </div>
    )
  }

  return (
    <div className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-5 space-y-5">
      {/* Header bar */}
      <div className="flex flex-wrap items-center justify-between gap-4 p-3 bg-surface border border-divider rounded-lg">
        <div className="flex items-center gap-2.5">
          <Link
            to={jobStatus.problem ? `/problems/${jobStatus.problem_id}` : '/'}
            className="flex items-center gap-1.5 text-xs text-muted hover:text-action transition-colors"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            <span>Problem workspace</span>
          </Link>
          <span className="text-divider">/</span>
          <span className="text-xs font-mono text-text">
            Job ID: <strong className="text-action">{jobId}</strong>
          </span>
        </div>

        <div className="flex items-center gap-2.5">
          {jobStatus.problem_id && (
            <Link to={`/problems/${jobStatus.problem_id}`}>
              <Button
                variant="secondary"
                size="sm"
                leftIcon={<RotateCcw className="w-3.5 h-3.5 text-action" />}
                className="text-xs font-mono"
              >
                Re-run solve
              </Button>
            </Link>
          )}

          <Button
            variant="outline"
            size="sm"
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

          <Badge
            variant={
              jobStatus.status === 'completed'
                ? 'success'
                : jobStatus.status === 'running'
                ? 'attention'
                : jobStatus.status === 'failed'
                ? 'error'
                : 'default'
            }
          >
            {jobStatus.status}
          </Badge>
        </div>
      </div>

      {/* Mobile View Toggle */}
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

      {/* Main Grid: ~35-40% Problem / ~60-65% Execution, or 100% Focused */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
        {/* Left Column: Problem Details */}
        {!isProblemCollapsed && (
          <div
            className={`lg:col-span-5 xl:col-span-4 bg-surface border border-divider rounded-lg p-5 max-h-[calc(100vh-140px)] sticky top-18 overflow-y-auto ${
              mobileView === 'problem' ? 'block' : 'hidden lg:block'
            }`}
          >
            {jobStatus.problem ? (
              <ProblemStatement problem={jobStatus.problem} />
            ) : (
              <p className="text-xs text-muted">
                Problem #{jobStatus.problem_id} details were not preserved with this job record.
              </p>
            )}
          </div>
        )}

        {/* Right Column: Reasoning & Results */}
        <div
          className={`${
            isProblemCollapsed
              ? 'lg:col-span-12'
              : 'lg:col-span-7 xl:col-span-8'
          } space-y-4 ${
            mobileView === 'workbench' ? 'block' : 'hidden lg:block'
          }`}
        >
          <div className="flex flex-wrap items-center justify-between border-b border-divider pb-2 gap-2">
            <div className="flex items-center gap-1 p-0.5 bg-canvas border border-divider rounded-lg">
              <button
                onClick={() => setActiveRightTab('results')}
                className={`flex items-center gap-1.5 px-3 py-1.5 rounded text-xs font-medium transition-colors cursor-pointer ${
                  activeRightTab === 'results'
                    ? 'bg-surface text-action font-semibold border border-divider shadow-xs'
                    : 'text-muted hover:text-text hover:bg-surface/50'
                }`}
              >
                <CheckCircle className="w-3.5 h-3.5" />
                <span>Evaluation</span>
              </button>

              <button
                onClick={() => setActiveRightTab('solutions')}
                className={`flex items-center gap-1.5 px-3 py-1.5 rounded text-xs font-medium transition-colors cursor-pointer ${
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
                className={`flex items-center gap-1.5 px-3 py-1.5 rounded text-xs font-medium transition-colors cursor-pointer ${
                  activeRightTab === 'workflow'
                    ? 'bg-surface text-action font-semibold border border-divider shadow-xs'
                    : 'text-muted hover:text-text hover:bg-surface/50'
                }`}
              >
                <Activity className="w-3.5 h-3.5" />
                <span>Execution</span>
              </button>

              <button
                onClick={() => setActiveRightTab('reflection')}
                className={`flex items-center gap-1.5 px-3 py-1.5 rounded text-xs font-medium transition-colors cursor-pointer ${
                  activeRightTab === 'reflection'
                    ? 'bg-surface text-action font-semibold border border-divider shadow-xs'
                    : 'text-muted hover:text-text hover:bg-surface/50'
                }`}
              >
                <RotateCcw className="w-3.5 h-3.5" />
                <span>Repairs ({jobStatus.repair_attempts})</span>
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

          <div>
            {activeRightTab === 'results' && (
              <TestResultsDashboard evaluation={jobStatus.evaluation} />
            )}

            {activeRightTab === 'solutions' && (
              <SolutionWorkspace
                solutions={jobStatus.solutions}
                isProblemCollapsed={isProblemCollapsed}
              />
            )}

            {activeRightTab === 'workflow' && (
              <WorkflowTimeline
                currentStage={jobStatus.current_stage}
                status={jobStatus.status}
                events={events}
                repairAttempts={jobStatus.repair_attempts}
                repairHistory={jobStatus.repair_history}
                error={jobStatus.error || sseError}
              />
            )}

            {activeRightTab === 'reflection' && (
              <ReflectionHistoryView
                repairHistory={jobStatus.repair_history}
                repairStatus={jobStatus.repair_status}
                repairAttempts={jobStatus.repair_attempts}
              />
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
