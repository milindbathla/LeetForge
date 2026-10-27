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
import { ArrowLeft, Code2, Activity, CheckCircle, RotateCcw } from 'lucide-react'

type RightTab = 'solutions' | 'workflow' | 'results' | 'reflection'

export const JobPage: React.FC = () => {
  const { jobId } = useParams<{ jobId: string }>()
  const [activeRightTab, setActiveRightTab] = useState<RightTab>('results')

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
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <Skeleton height="500px" />
          <Skeleton height="500px" />
        </div>
      </div>
    )
  }

  if (error || !jobStatus) {
    return (
      <div className="max-w-2xl mx-auto py-12 px-4 text-center space-y-4">
        <h2 className="text-xl font-bold text-rose-400">Job Not Found</h2>
        <p className="text-sm text-[#94A3B8]">
          {(error as any)?.message ||
            `Job ${jobId} could not be retrieved. In-memory jobs may have expired if the backend server was restarted.`}
        </p>
        <Link to="/">
          <Button variant="secondary">Back to Problems</Button>
        </Link>
      </div>
    )
  }

  return (
    <div className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-6 space-y-6">
      {/* Header bar */}
      <div className="flex flex-wrap items-center justify-between gap-4 p-3 bg-[#111821] border border-[#263341] rounded-xl">
        <div className="flex items-center gap-3">
          <Link
            to={jobStatus.problem ? `/problems/${jobStatus.problem_id}` : '/'}
            className="flex items-center gap-1.5 text-xs text-[#94A3B8] hover:text-[#38BDF8] transition-colors"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            <span>Problem Workspace</span>
          </Link>
          <span className="text-[#263341]">/</span>
          <span className="text-xs font-mono text-[#E5E7EB]">
            Job ID: <strong className="text-[#38BDF8]">{jobId}</strong>
          </span>
        </div>

        <Badge
          variant={
            jobStatus.status === 'completed'
              ? 'success'
              : jobStatus.status === 'running'
              ? 'info'
              : jobStatus.status === 'failed'
              ? 'error'
              : 'default'
          }
        >
          {jobStatus.status.toUpperCase()}
        </Badge>
      </div>

      {/* Main Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left Column: Problem Details */}
        <div className="lg:col-span-5 bg-[#111821] border border-[#263341] rounded-xl p-5 shadow-sm max-h-[85vh] overflow-y-auto">
          {jobStatus.problem ? (
            <ProblemStatement problem={jobStatus.problem} />
          ) : (
            <p className="text-xs text-[#94A3B8]">
              Problem #{jobStatus.problem_id} details were not preserved with this job.
            </p>
          )}
        </div>

        {/* Right Column: Reasoning & Results */}
        <div className="lg:col-span-7 space-y-4">
          <div className="flex items-center justify-between border-b border-[#263341] pb-2">
            <div className="flex items-center gap-1 p-1 bg-[#111821] border border-[#263341] rounded-lg">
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
              </button>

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
                <span>Reflection ({jobStatus.repair_attempts})</span>
              </button>
            </div>
          </div>

          <div>
            {activeRightTab === 'results' && (
              <TestResultsDashboard evaluation={jobStatus.evaluation} />
            )}

            {activeRightTab === 'solutions' && (
              <SolutionWorkspace solutions={jobStatus.solutions} />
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
