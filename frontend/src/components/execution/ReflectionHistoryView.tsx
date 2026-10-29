import React, { useState } from 'react'
import type { RepairAttempt, RepairStatus } from '../../api/types'
import { Card } from '../ui/Card'
import { Badge } from '../ui/Badge'
import { Alert } from '../ui/Alert'
import { CodeViewer } from '../solutions/CodeViewer'
import {
  RefreshCw,
  CheckCircle2,
  XCircle,
  History,
  GitCompare,
} from 'lucide-react'

export interface ReflectionHistoryViewProps {
  repairHistory: RepairAttempt[]
  repairStatus: RepairStatus
  repairAttempts: number
}

export const ReflectionHistoryView: React.FC<ReflectionHistoryViewProps> = ({
  repairHistory,
  repairStatus,
  repairAttempts: _repairAttempts,
}) => {
  const [selectedAttemptIndex, setSelectedAttemptIndex] = useState<number>(0)
  const [showDiff, setShowDiff] = useState<boolean>(false)

  if (repairStatus === 'disabled') {
    return (
      <Card title="Reflection and Self-Correction">
        <Alert variant="info" title="Self-repair disabled">
          Repair limit was set to 0. Reflection and automated self-correction were skipped for this solve job.
        </Alert>
      </Card>
    )
  }

  if (repairHistory.length === 0) {
    if (repairStatus === 'not_needed') {
      return (
        <Card title="Reflection and Self-Correction">
          <div className="flex flex-col items-center justify-center p-8 text-center space-y-2">
            <CheckCircle2 className="w-8 h-8 text-success" />
            <h4 className="text-sm font-semibold text-text">
              No Repair Needed
            </h4>
            <p className="text-xs text-muted max-w-sm">
              The generated candidates compiled cleanly and passed the available official examples on the first attempt.
            </p>
          </div>
        </Card>
      )
    }

    return (
      <Card title="Reflection and Self-Correction">
        <div className="flex flex-col items-center justify-center p-8 text-center space-y-2">
          <History className="w-8 h-8 text-subtle" />
          <h4 className="text-sm font-semibold text-text">
            No Reflection Iterations Recorded
          </h4>
          <p className="text-xs text-muted max-w-sm">
            Status: <span className="font-mono text-action">{repairStatus}</span>
          </p>
        </div>
      </Card>
    )
  }

  const activeAttempt = repairHistory[selectedAttemptIndex] || repairHistory[0]

  return (
    <Card title={`Reflection & Self-Correction History (${repairHistory.length} Iterations)`}>
      <div className="space-y-4">
        {/* Iteration Selector Chips */}
        <div className="flex flex-wrap items-center gap-2 p-2 bg-canvas border border-divider rounded-lg">
          <span className="text-xs text-muted font-medium mr-1 flex items-center gap-1 font-mono">
            <RefreshCw className="w-3.5 h-3.5 text-attention" />
            Attempts:
          </span>
          {repairHistory.map((attempt, idx) => (
            <button
              key={attempt.attempt_number}
              onClick={() => setSelectedAttemptIndex(idx)}
              className={`px-3 py-1 rounded text-xs font-mono transition-colors cursor-pointer flex items-center gap-1.5 ${
                selectedAttemptIndex === idx
                  ? 'bg-action text-canvas font-semibold'
                  : 'bg-surface text-muted hover:text-text border border-divider'
              }`}
            >
              <span>#{attempt.attempt_number}</span>
              {attempt.is_improvement ? (
                <CheckCircle2 className="w-3 h-3 text-success" />
              ) : (
                <XCircle className="w-3 h-3 text-failure" />
              )}
            </button>
          ))}
        </div>

        {/* Selected Attempt Details */}
        <div className="space-y-4">
          <div className="p-4 bg-canvas border border-divider rounded-lg space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-divider pb-3">
              <div className="flex items-center gap-2">
                <span className="text-xs font-mono font-semibold text-action">
                  Iteration #{activeAttempt.attempt_number}
                </span>
                <Badge variant="accent" size="sm">
                  Target: {activeAttempt.candidate_type}
                </Badge>
                <Badge variant="error" size="sm">
                  Failure: {activeAttempt.failure_type}
                </Badge>
              </div>

              <div>
                <Badge
                  variant={activeAttempt.is_improvement ? 'success' : 'error'}
                  size="sm"
                >
                  {activeAttempt.is_improvement ? 'Improvement' : 'No Improvement / Regressed'}
                </Badge>
              </div>
            </div>

            {/* Root Cause & Proposed Fix */}
            {activeAttempt.reflection_analysis && (
              <div className="space-y-1 text-xs">
                <span className="font-medium text-attention font-mono text-[11px] block">
                  Root cause diagnosis
                </span>
                <p className="text-text leading-relaxed bg-surface p-3 rounded border border-divider">
                  {activeAttempt.reflection_analysis}
                </p>
              </div>
            )}

            {/* Re-evaluation Verdict */}
            <div className="flex flex-wrap items-center justify-between text-xs pt-1 text-muted">
              <span>
                Re-evaluation verdict:{' '}
                <strong className="text-text font-mono">
                  {activeAttempt.evaluation_verdict || 'Pending / N/A'}
                </strong>
              </span>
              {activeAttempt.official_cases_passed !== null && (
                <span>
                  Official passed:{' '}
                  <strong className="text-success font-mono">
                    {activeAttempt.official_cases_passed} / {activeAttempt.official_cases_evaluated}
                  </strong>
                </span>
              )}
            </div>
          </div>

          {/* Code Inspection: Original vs Repaired Code */}
          {activeAttempt.corrected_code && (
            <div className="space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h4 className="text-xs font-semibold text-text flex items-center gap-1.5">
                  <GitCompare className="w-3.5 h-3.5 text-action" />
                  Code revision inspection
                </h4>
                <div className="flex items-center gap-1 text-xs p-0.5 rounded bg-canvas border border-divider">
                  <button
                    onClick={() => setShowDiff(false)}
                    className={`px-2.5 py-1 rounded text-xs transition-colors cursor-pointer ${
                      !showDiff
                        ? 'bg-surface text-action font-semibold border border-divider shadow-xs'
                        : 'text-muted hover:text-text'
                    }`}
                  >
                    Repaired code
                  </button>
                  <button
                    onClick={() => setShowDiff(true)}
                    title="Side-by-side comparison"
                    aria-label="Side-by-side comparison"
                    className={`px-2 sm:px-2.5 py-1 rounded text-xs transition-colors cursor-pointer ${
                      showDiff
                        ? 'bg-surface text-action font-semibold border border-divider shadow-xs'
                        : 'text-muted hover:text-text'
                    }`}
                  >
                    Side-by-side
                  </button>
                </div>
              </div>

              {showDiff ? (
                <div className="grid grid-cols-1 xl:grid-cols-2 gap-3">
                  <div>
                    <span className="text-xs text-failure font-mono font-medium block mb-1">
                      Original (failing)
                    </span>
                    <CodeViewer
                      code={activeAttempt.original_code}
                      title="Original Code"
                      height="350px"
                    />
                  </div>
                  <div>
                    <span className="text-xs text-success font-mono font-medium block mb-1">
                      Repaired candidate
                    </span>
                    <CodeViewer
                      code={activeAttempt.corrected_code}
                      title="Corrected Code"
                      height="350px"
                    />
                  </div>
                </div>
              ) : (
                <CodeViewer
                  code={activeAttempt.corrected_code}
                  title="Corrected C++ Implementation"
                  height="350px"
                />
              )}
            </div>
          )}
        </div>
      </div>
    </Card>
  )
}
