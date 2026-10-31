import React from 'react'
import type { StageEvent, JobStatus, RepairAttempt } from '../../api/types'
import { Card } from '../ui/Card'
import { Badge } from '../ui/Badge'
import { CheckCircle2, Clock, XCircle, AlertTriangle, RefreshCw, MinusCircle } from 'lucide-react'

export interface WorkflowTimelineProps {
  currentStage: string
  status: JobStatus
  events: StageEvent[]
  repairAttempts?: number
  repairHistory?: RepairAttempt[]
  error?: string | null
  errorCategory?: string | null
  failedStage?: string | null
  hasProblem?: boolean
  hasSolutions?: boolean
  hasTests?: boolean
  hasEvaluation?: boolean
  connectionWarning?: string | null
}

interface StageDefinition {
  id: string
  label: string
  description: string
}

const BASE_STAGES: StageDefinition[] = [
  { id: 'fetch_problem', label: 'Fetch Problem', description: 'Retrieve problem statement and signature from LeetCode' },
  { id: 'generate_solutions', label: 'Generate Solutions', description: 'Synthesize brute-force and optimized C++17 candidates' },
  { id: 'generate_tests', label: 'Generate Tests', description: 'Build official examples & boundary test harness contracts' },
  { id: 'evaluate_candidates', label: 'Evaluate Candidates', description: 'Compile with GCC and run differential test suite' },
  { id: 'finalize_result', label: 'Finalize Results', description: 'Assemble evidence report and verification verdict' },
]

export const WorkflowTimeline: React.FC<WorkflowTimelineProps> = React.memo(({
  currentStage,
  status,
  events,
  repairAttempts = 0,
  repairHistory = [],
  error,
  errorCategory,
  failedStage,
  hasProblem = false,
  hasSolutions = false,
  hasTests = false,
  hasEvaluation = false,
  connectionWarning = null,
}) => {
  // Memoize stage states derived from events and flags
  const stageStates = React.useMemo(() => {
    const states: Record<string, 'completed' | 'running' | 'failed' | 'pending' | 'skipped'> = {}
    const isTerminal =
      status === 'completed' ||
      status === 'unsupported' ||
      status === 'inconclusive' ||
      status === 'failed'

    // Pre-calculate event presence in a single pass O(E) instead of multiple O(E) scans
    const completedEvents = new Set<string>()
    const failedEvents = new Set<string>()
    for (const e of events) {
      if (e.event === 'stage_completed') completedEvents.add(e.stage)
      if (e.event === 'stage_failed') failedEvents.add(e.stage)
    }

    for (const stage of BASE_STAGES) {
      const stageId = stage.id
      if (failedStage === stageId || failedEvents.has(stageId)) {
        states[stageId] = 'failed'
        continue
      }

      const hasCompletedEvent = completedEvents.has(stageId)
      if (stageId === 'fetch_problem' && (hasProblem || hasCompletedEvent)) {
        states[stageId] = 'completed'
        continue
      }
      if (stageId === 'generate_solutions' && (hasSolutions || hasCompletedEvent)) {
        states[stageId] = 'completed'
        continue
      }
      if (stageId === 'generate_tests' && (hasTests || hasCompletedEvent)) {
        states[stageId] = 'completed'
        continue
      }
      if (stageId === 'evaluate_candidates' && (hasEvaluation || hasCompletedEvent)) {
        states[stageId] = 'completed'
        continue
      }
      if (stageId === 'finalize_result' && isTerminal) {
        states[stageId] = 'completed'
        continue
      }

      if (status === 'running' && currentStage === stageId) {
        states[stageId] = 'running'
        continue
      }

      if (isTerminal) {
        states[stageId] = 'skipped'
        continue
      }

      states[stageId] = 'pending'
    }
    return states
  }, [events, failedStage, hasProblem, hasSolutions, hasTests, hasEvaluation, status, currentStage])

  const getStageState = (stageId: string): 'completed' | 'running' | 'failed' | 'pending' | 'skipped' => {
    return stageStates[stageId] || 'pending'
  }

  const renderStatusIcon = (state: 'completed' | 'running' | 'failed' | 'pending' | 'skipped') => {
    switch (state) {
      case 'completed':
        return <CheckCircle2 className="w-4 h-4 text-success shrink-0" />
      case 'running':
        return <RefreshCw className="w-4 h-4 text-attention shrink-0 animate-spin" />
      case 'failed':
        return <XCircle className="w-4 h-4 text-failure shrink-0" />
      case 'skipped':
        return <MinusCircle className="w-4 h-4 text-disabled shrink-0" />
      default:
        return <Clock className="w-4 h-4 text-disabled shrink-0" />
    }
  }

  return (
    <Card title="LangGraph Execution Trace" className="space-y-4">
      {/* High-level status bar */}
      <div className="flex flex-wrap items-center justify-between gap-2 p-3 bg-canvas border border-divider rounded-lg">
        <div className="flex items-center gap-2">
          <Badge
            variant={
              status === 'completed'
                ? 'success'
                : status === 'running'
                ? 'attention'
                : status === 'failed'
                ? 'error'
                : 'default'
            }
            size="md"
          >
            {status}
          </Badge>
          <span className="text-xs text-text font-mono">
            Stage: <strong className="text-action">{currentStage}</strong>
          </span>
          {failedStage && (
            <span className="text-xs text-failure font-mono">
              (Failed at: <strong>{failedStage}</strong>)
            </span>
          )}
        </div>

        {repairAttempts > 0 && (
          <span className="text-xs px-2.5 py-0.5 rounded bg-attention/14 text-attention border border-attention/35 font-mono">
            {repairAttempts} repair attempt{repairAttempts > 1 ? 's' : ''}
          </span>
        )}
      </div>

      {error && (
        <div className="p-3.5 bg-failure/8 border border-failure/30 rounded-lg text-xs text-failure space-y-2">
          <div className="flex items-start gap-2.5">
            <AlertTriangle className="w-4 h-4 text-failure shrink-0 mt-0.5" />
            <div className="space-y-1.5 flex-1">
              <div className="flex items-center gap-2 flex-wrap">
                <span className="font-semibold text-failure">Execution error</span>
                {errorCategory && (
                  <Badge variant="error" size="sm" className="font-mono text-[10px]">
                    {errorCategory}
                  </Badge>
                )}
                {failedStage && (
                  <span className="text-[11px] text-muted font-mono">
                    stage: <strong>{failedStage}</strong>
                  </span>
                )}
              </div>
              <p className="text-text font-sans text-xs leading-relaxed">{error}</p>
            </div>
          </div>
        </div>
      )}

      {connectionWarning && !error && status === 'running' && (
        <div className="p-3 bg-attention/8 border border-attention/30 rounded-lg text-xs text-text flex items-center gap-2">
          <RefreshCw className="w-3.5 h-3.5 text-attention animate-spin shrink-0" />
          <span className="font-medium text-attention">{connectionWarning}</span>
        </div>
      )}

      {/* Stage Progression Steps Rail */}
      <div className="relative border-l-2 border-divider ml-4 pl-4 space-y-5 py-1">
        {BASE_STAGES.map((stage, idx) => {
          const state = getStageState(stage.id)
          const isCurrent = currentStage === stage.id

          return (
            <div key={stage.id} className="relative group">
              {/* Timeline marker */}
              <div
                className={`absolute -left-[25px] top-0.5 w-4 h-4 rounded-full bg-canvas flex items-center justify-center transition-colors ${
                  state === 'completed'
                    ? 'ring-2 ring-success/50'
                    : state === 'running'
                    ? 'ring-2 ring-attention'
                    : state === 'failed'
                    ? 'ring-2 ring-failure/50'
                    : state === 'skipped'
                    ? 'ring-1 ring-divider opacity-60'
                    : 'ring-1 ring-divider'
                }`}
              >
                {renderStatusIcon(state)}
              </div>

              <div className="flex items-start justify-between gap-2">
                <div>
                  <h4
                    className={`text-xs font-semibold tracking-tight ${
                      isCurrent
                        ? 'text-attention'
                        : state === 'completed'
                        ? 'text-text'
                        : state === 'failed'
                        ? 'text-failure'
                        : state === 'skipped'
                        ? 'text-disabled'
                        : 'text-muted'
                    }`}
                  >
                    {idx + 1}. {stage.label}
                  </h4>
                  <p className="text-[11px] text-subtle mt-0.5 leading-normal">
                    {stage.description}
                  </p>
                </div>

                <Badge
                  variant={
                    state === 'completed'
                      ? 'success'
                      : state === 'running'
                      ? 'attention'
                      : state === 'failed'
                      ? 'error'
                      : 'default'
                  }
                  size="sm"
                >
                  {state}
                </Badge>
              </div>

              {/* Show repair cycles inserted after evaluate_candidates */}
              {stage.id === 'evaluate_candidates' && repairHistory.length > 0 && (
                <div className="mt-3 ml-2 pl-3 border-l-2 border-attention/40 space-y-2 py-1">
                  <span className="text-[11px] font-mono text-attention font-medium block">
                    Self-correction loop:
                  </span>
                  {repairHistory.map((attempt) => (
                    <div
                      key={attempt.attempt_number}
                      className="p-2.5 rounded bg-canvas border border-divider text-xs space-y-1"
                    >
                      <div className="flex items-center justify-between text-[11px]">
                        <span className="font-mono text-attention font-semibold">
                          Attempt #{attempt.attempt_number} ({attempt.candidate_type})
                        </span>
                        <span className="text-[10px] text-subtle">
                          Trigger: {attempt.failure_type}
                        </span>
                      </div>
                      {attempt.reflection_analysis && (
                        <p className="text-[11px] text-muted italic line-clamp-2">
                          "{attempt.reflection_analysis}"
                        </p>
                      )}
                      <div className="flex items-center gap-2 pt-1 text-[10px] font-mono">
                        <span className={attempt.is_improvement ? 'text-success' : 'text-failure'}>
                          {attempt.is_improvement ? '✓ Improved' : '✗ Regression / No improvement'}
                        </span>
                        {attempt.official_cases_passed !== null && (
                          <span className="text-subtle">
                            • {attempt.official_cases_passed}/{attempt.official_cases_evaluated} official passed
                          </span>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )
        })}
      </div>

      {/* Live SSE Event Stream Log */}
      {events.length > 0 && (
        <div className="pt-2 border-t border-divider space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-subtle font-mono">
              Live event log ({events.length})
            </span>
          </div>
          <div className="max-h-40 overflow-y-auto p-2 bg-canvas rounded border border-divider font-mono text-[11px] space-y-1.5">
            {events.slice(-8).map((evt, idx) => (
              <div key={idx} className="flex items-start gap-2 leading-tight">
                <span className="text-disabled shrink-0">
                  {new Date(evt.timestamp).toLocaleTimeString()}
                </span>
                <span className="text-action shrink-0 font-medium">
                  [{evt.stage}]
                </span>
                <span className="text-text">{evt.message}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </Card>
  )
})
