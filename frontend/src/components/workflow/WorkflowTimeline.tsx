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

export const WorkflowTimeline: React.FC<WorkflowTimelineProps> = ({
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
}) => {
  // Determine accurate status for a standard stage
  const getStageState = (stageId: string): 'completed' | 'running' | 'failed' | 'pending' | 'skipped' => {
    // 1. Explicit failure on this stage
    if (failedStage === stageId) {
      return 'failed'
    }
    const hasFailedEvent = events.some((e) => e.stage === stageId && e.event === 'stage_failed')
    if (hasFailedEvent) {
      return 'failed'
    }

    // 2. Explicit completion based on artifact presence or stage_completed event
    const hasCompletedEvent = events.some((e) => e.stage === stageId && e.event === 'stage_completed')
    if (stageId === 'fetch_problem' && (hasProblem || hasCompletedEvent)) {
      return 'completed'
    }
    if (stageId === 'generate_solutions' && (hasSolutions || hasCompletedEvent)) {
      return 'completed'
    }
    if (stageId === 'generate_tests' && (hasTests || hasCompletedEvent)) {
      return 'completed'
    }
    if (stageId === 'evaluate_candidates' && (hasEvaluation || hasCompletedEvent)) {
      return 'completed'
    }
    if (stageId === 'finalize_result') {
      const isTerminal = status === 'completed' || status === 'unsupported' || status === 'inconclusive' || status === 'failed'
      if (isTerminal) {
        return 'completed'
      }
    }

    // 3. Currently executing stage
    if (status === 'running' && currentStage === stageId) {
      return 'running'
    }

    // 4. Downstream skipped stages when workflow has terminated without running them
    const isTerminal = status === 'completed' || status === 'unsupported' || status === 'inconclusive' || status === 'failed'
    if (isTerminal) {
      return 'skipped'
    }

    // 5. Queued/pending in active pipeline
    return 'pending'
  }

  const renderStatusIcon = (state: 'completed' | 'running' | 'failed' | 'pending' | 'skipped') => {
    switch (state) {
      case 'completed':
        return <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
      case 'running':
        return <RefreshCw className="w-4 h-4 text-[#38BDF8] shrink-0 animate-spin" />
      case 'failed':
        return <XCircle className="w-4 h-4 text-rose-400 shrink-0" />
      case 'skipped':
        return <MinusCircle className="w-4 h-4 text-slate-500 shrink-0" />
      default:
        return <Clock className="w-4 h-4 text-[#94A3B8]/60 shrink-0" />
    }
  }

  return (
    <Card title="LangGraph Agentic Execution Graph" className="space-y-4">
      {/* High-level status bar */}
      <div className="flex flex-wrap items-center justify-between gap-2 p-3 bg-[#0B0F14] border border-[#263341] rounded-lg">
        <div className="flex items-center gap-2">
          <Badge
            variant={
              status === 'completed'
                ? 'success'
                : status === 'running'
                ? 'info'
                : status === 'failed'
                ? 'error'
                : 'default'
            }
            size="md"
          >
            {status.toUpperCase()}
          </Badge>
          <span className="text-xs text-[#E5E7EB] font-mono">
            Stage: <strong className="text-[#38BDF8]">{currentStage}</strong>
          </span>
          {failedStage && (
            <span className="text-xs text-rose-400 font-mono">
              (Failed at: <strong>{failedStage}</strong>)
            </span>
          )}
        </div>

        {repairAttempts > 0 && (
          <span className="text-xs px-2.5 py-0.5 rounded-full bg-amber-950/60 text-amber-400 border border-amber-800/60 font-mono">
            {repairAttempts} Reflection Cycle{repairAttempts > 1 ? 's' : ''}
          </span>
        )}
      </div>

      {error && (
        <div className="p-3.5 bg-rose-950/40 border border-rose-800/60 rounded-lg text-xs text-rose-300 space-y-2">
          <div className="flex items-start gap-2.5">
            <AlertTriangle className="w-4 h-4 text-rose-400 shrink-0 mt-0.5" />
            <div className="space-y-1.5 flex-1">
              <div className="flex items-center gap-2 flex-wrap">
                <span className="font-semibold text-rose-200">Execution Error</span>
                {errorCategory && (
                  <Badge variant="error" size="sm" className="font-mono text-[10px]">
                    {errorCategory}
                  </Badge>
                )}
                {failedStage && (
                  <span className="text-[11px] text-rose-400 font-mono">
                    stage: <strong>{failedStage}</strong>
                  </span>
                )}
              </div>
              <p className="text-[#E5E7EB] font-sans text-xs leading-relaxed">{error}</p>
            </div>
          </div>
        </div>
      )}

      {/* Stage Progression Steps */}
      <div className="relative border-l-2 border-[#263341] ml-4 pl-4 space-y-6 py-2">
        {BASE_STAGES.map((stage, idx) => {
          const state = getStageState(stage.id)
          const isCurrent = currentStage === stage.id

          return (
            <div key={stage.id} className="relative group">
              {/* Timeline marker */}
              <div
                className={`absolute -left-[25px] top-0.5 w-4 h-4 rounded-full bg-[#111821] flex items-center justify-center transition-all ${
                  state === 'completed'
                    ? 'ring-2 ring-emerald-500/40'
                    : state === 'running'
                    ? 'ring-2 ring-sky-500/40 animate-pulse'
                    : state === 'failed'
                    ? 'ring-2 ring-rose-500/40'
                    : state === 'skipped'
                    ? 'ring-1 ring-slate-700/50 opacity-60'
                    : 'ring-1 ring-[#263341]'
                }`}
              >
                {renderStatusIcon(state)}
              </div>

              <div className="flex items-start justify-between gap-2">
                <div>
                  <h4
                    className={`text-xs font-semibold tracking-wide ${
                      isCurrent
                        ? 'text-[#38BDF8]'
                        : state === 'completed'
                        ? 'text-[#E5E7EB]'
                        : state === 'failed'
                        ? 'text-rose-400'
                        : state === 'skipped'
                        ? 'text-slate-500'
                        : 'text-[#94A3B8]'
                    }`}
                  >
                    {idx + 1}. {stage.label}
                  </h4>
                  <p className="text-[11px] text-[#94A3B8] mt-0.5 leading-normal">
                    {stage.description}
                  </p>
                </div>

                <Badge
                  variant={
                    state === 'completed'
                      ? 'success'
                      : state === 'running'
                      ? 'info'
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
                <div className="mt-3 ml-2 pl-3 border-l-2 border-amber-500/40 space-y-2 py-1">
                  <span className="text-[10px] font-mono uppercase text-amber-400 font-bold tracking-wider">
                    Self-Correction & Reflection Loop:
                  </span>
                  {repairHistory.map((attempt) => (
                    <div
                      key={attempt.attempt_number}
                      className="p-2.5 rounded bg-[#0B0F14] border border-amber-500/30 text-xs space-y-1"
                    >
                      <div className="flex items-center justify-between text-[11px]">
                        <span className="font-mono text-amber-300 font-semibold">
                          Iteration #{attempt.attempt_number} ({attempt.candidate_type})
                        </span>
                        <span className="text-[10px] text-[#94A3B8]">
                          Trigger: {attempt.failure_type}
                        </span>
                      </div>
                      {attempt.reflection_analysis && (
                        <p className="text-[11px] text-[#94A3B8] italic line-clamp-2">
                          "{attempt.reflection_analysis}"
                        </p>
                      )}
                      <div className="flex items-center gap-2 pt-1 text-[10px] font-mono">
                        <span className={attempt.is_improvement ? 'text-emerald-400' : 'text-rose-400'}>
                          {attempt.is_improvement ? '✓ Improved' : '✗ Regression/No Improvement'}
                        </span>
                        {attempt.official_cases_passed !== null && (
                          <span className="text-[#94A3B8]">
                            • {attempt.official_cases_passed}/{attempt.official_cases_evaluated} Official Passed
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
        <div className="pt-2 border-t border-[#263341] space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-[#94A3B8] uppercase tracking-wider">
              Live Event Log ({events.length})
            </span>
          </div>
          <div className="max-h-40 overflow-y-auto p-2 bg-[#0B0F14] rounded-lg border border-[#263341] font-mono text-[11px] space-y-1.5">
            {events.slice(-8).map((evt, idx) => (
              <div key={idx} className="flex items-start gap-2 leading-tight">
                <span className="text-[#94A3B8]/60 shrink-0">
                  {new Date(evt.timestamp).toLocaleTimeString()}
                </span>
                <span className="text-[#38BDF8] shrink-0 font-bold">
                  [{evt.stage}]
                </span>
                <span className="text-[#E5E7EB]">{evt.message}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </Card>
  )
}
