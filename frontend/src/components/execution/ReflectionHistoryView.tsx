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
  AlertTriangle,
  History,
  GitCompare,
  ArrowRight,
  ShieldAlert,
} from 'lucide-react'

export interface ReflectionHistoryViewProps {
  repairHistory: RepairAttempt[]
  repairStatus: RepairStatus
  repairAttempts: number
}

export const ReflectionHistoryView: React.FC<ReflectionHistoryViewProps> = ({
  repairHistory,
  repairStatus,
  repairAttempts,
}) => {
  const [selectedAttemptIndex, setSelectedAttemptIndex] = useState<number>(0)
  const [showDiff, setShowDiff] = useState<boolean>(false)

  if (repairStatus === 'disabled') {
    return (
      <Card title="Reflection and Self-Correction">
        <Alert variant="info" title="Self-Repair Disabled">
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
            <CheckCircle2 className="w-8 h-8 text-emerald-400" />
            <h4 className="text-sm font-semibold text-[#E5E7EB]">
              No Repair Needed
            </h4>
            <p className="text-xs text-[#94A3B8] max-w-sm">
              The generated candidates compiled cleanly and passed the available official examples on the first attempt.
            </p>
          </div>
        </Card>
      )
    }

    return (
      <Card title="Reflection and Self-Correction">
        <div className="flex flex-col items-center justify-center p-8 text-center space-y-2">
          <History className="w-8 h-8 text-[#94A3B8]" />
          <h4 className="text-sm font-semibold text-[#E5E7EB]">
            No Reflection Iterations Recorded
          </h4>
          <p className="text-xs text-[#94A3B8] max-w-sm">
            Status: <span className="font-mono text-[#38BDF8]">{repairStatus}</span>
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
        <div className="flex flex-wrap items-center gap-2 p-2 bg-[#0B0F14] border border-[#263341] rounded-lg">
          <span className="text-xs text-[#94A3B8] font-medium mr-1 flex items-center gap-1">
            <RefreshCw className="w-3.5 h-3.5 text-[#38BDF8]" />
            Attempts:
          </span>
          {repairHistory.map((attempt, idx) => (
            <button
              key={attempt.attempt_number}
              onClick={() => setSelectedAttemptIndex(idx)}
              className={`px-3 py-1 rounded text-xs font-mono transition-colors cursor-pointer flex items-center gap-1.5 ${
                selectedAttemptIndex === idx
                  ? 'bg-[#38BDF8] text-[#0B0F14] font-bold'
                  : 'bg-[#17212B] text-[#94A3B8] hover:text-[#E5E7EB] border border-[#263341]'
              }`}
            >
              <span>#{attempt.attempt_number}</span>
              {attempt.is_improvement ? (
                <CheckCircle2 className="w-3 h-3 text-emerald-500" />
              ) : (
                <XCircle className="w-3 h-3 text-rose-500" />
              )}
            </button>
          ))}
        </div>

        {/* Selected Attempt Details */}
        <div className="space-y-4">
          <div className="p-4 bg-[#0B0F14] border border-[#263341] rounded-lg space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#263341] pb-3">
              <div className="flex items-center gap-2">
                <span className="text-xs font-mono font-bold text-[#38BDF8]">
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
                <span className="font-semibold text-amber-400 uppercase tracking-wider text-[10px]">
                  Root Cause Diagnosis
                </span>
                <p className="text-[#E5E7EB] leading-relaxed bg-[#111821] p-3 rounded border border-[#263341]">
                  {activeAttempt.reflection_analysis}
                </p>
              </div>
            )}

            {/* Re-evaluation Verdict */}
            <div className="flex flex-wrap items-center justify-between text-xs pt-1 text-[#94A3B8]">
              <span>
                Re-evaluation Verdict:{' '}
                <strong className="text-[#E5E7EB] font-mono">
                  {activeAttempt.evaluation_verdict || 'Pending / N/A'}
                </strong>
              </span>
              {activeAttempt.official_cases_passed !== null && (
                <span>
                  Official Passed:{' '}
                  <strong className="text-emerald-400 font-mono">
                    {activeAttempt.official_cases_passed} / {activeAttempt.official_cases_evaluated}
                  </strong>
                </span>
              )}
            </div>
          </div>

          {/* Code Inspection: Original vs Repaired Code */}
          {activeAttempt.corrected_code && (
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <h4 className="text-xs font-semibold text-[#E5E7EB] flex items-center gap-1.5">
                  <GitCompare className="w-3.5 h-3.5 text-[#38BDF8]" />
                  Code Revision Inspection
                </h4>
                <div className="flex items-center gap-1 text-xs">
                  <button
                    onClick={() => setShowDiff(false)}
                    className={`px-2.5 py-1 rounded text-xs transition-colors cursor-pointer ${
                      !showDiff ? 'bg-[#263341] text-[#38BDF8] font-bold' : 'text-[#94A3B8]'
                    }`}
                  >
                    Repaired Code
                  </button>
                  <button
                    onClick={() => setShowDiff(true)}
                    className={`px-2.5 py-1 rounded text-xs transition-colors cursor-pointer ${
                      showDiff ? 'bg-[#263341] text-[#38BDF8] font-bold' : 'text-[#94A3B8]'
                    }`}
                  >
                    Compare Original vs Repaired
                  </button>
                </div>
              </div>

              {showDiff ? (
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-3">
                  <div>
                    <span className="text-xs text-rose-400 font-mono font-semibold block mb-1">
                      ORIGINAL (FAILING)
                    </span>
                    <CodeViewer
                      code={activeAttempt.original_code}
                      title="Original Code"
                      height="350px"
                    />
                  </div>
                  <div>
                    <span className="text-xs text-emerald-400 font-mono font-semibold block mb-1">
                      REPAIRED CANDIDATE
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
