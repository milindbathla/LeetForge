import React from 'react'
import type { EvaluationSummary, TestCaseEvaluation } from '../../api/types'
import { Card } from '../ui/Card'
import { Badge } from '../ui/Badge'
import { Alert } from '../ui/Alert'
import {
  CheckCircle2,
  XCircle,
  AlertTriangle,
  Scale,
  Clock,
  Terminal,
  ShieldCheck,
  Check,
} from 'lucide-react'

export interface TestResultsDashboardProps {
  evaluation: EvaluationSummary | null
  isLoading?: boolean
}

export const TestResultsDashboard: React.FC<TestResultsDashboardProps> = ({
  evaluation,
  isLoading = false,
}) => {
  if (isLoading) {
    return (
      <Card title="Executing C++ Test Harnesses...">
        <div className="flex flex-col items-center justify-center p-8 space-y-3">
          <div className="w-8 h-8 rounded-full border-2 border-emerald-400 border-t-transparent animate-spin" />
          <p className="text-xs text-[#94A3B8] font-mono">
            Compiling C++ candidates with g++ and executing differential harness...
          </p>
        </div>
      </Card>
    )
  }

  if (!evaluation) {
    return (
      <Card title="Evaluation & Verification">
        <div className="flex flex-col items-center justify-center p-8 text-center space-y-2">
          <ShieldCheck className="w-8 h-8 text-[#94A3B8]" />
          <p className="text-sm text-[#E5E7EB] font-medium">No Execution Results</p>
          <p className="text-xs text-[#94A3B8] max-w-sm">
            Run a solve job to compile candidates, evaluate official examples, and test differential agreement.
          </p>
        </div>
      </Card>
    )
  }

  const getVerdictBadge = (verdict: string) => {
    switch (verdict) {
      case 'official_examples_passed':
        return <Badge variant="success">Official Examples Passed</Badge>
      case 'differential_agreement':
        return <Badge variant="success">Differential Agreement</Badge>
      case 'official_example_failed':
        return <Badge variant="error">Official Example Failed</Badge>
      case 'differential_mismatch':
        return <Badge variant="warning">Differential Mismatch</Badge>
      case 'compilation_error':
        return <Badge variant="error">Compilation Error</Badge>
      case 'runtime_error':
        return <Badge variant="error">Runtime Error</Badge>
      case 'timeout':
        return <Badge variant="warning">Timeout</Badge>
      case 'unsupported':
        return <Badge variant="warning">Unsupported Structure</Badge>
      default:
        return <Badge variant="default">{verdict}</Badge>
    }
  }

  const allOfficialPassed =
    evaluation.official_cases_evaluated > 0 &&
    evaluation.official_cases_passed === evaluation.official_cases_evaluated

  return (
    <div className="space-y-4">
      {/* Top Banner with Strict Truth In Labeling Notice */}
      {allOfficialPassed ? (
        <Alert
          variant="info"
          title="Official Example Verification Passed"
        >
          Passed all {evaluation.official_cases_passed} available official LeetCode examples. Correctness on unseen inputs or extreme edge constraints is not guaranteed.
        </Alert>
      ) : evaluation.compilation_errors > 0 ? (
        <Alert
          variant="error"
          title="Compilation Error Encountered"
        >
          One or more C++ candidates failed compilation. Inspect compiler output and reflection logs below.
        </Alert>
      ) : (
        <Alert
          variant="warning"
          title="Verification Evidence"
        >
          {evaluation.confidence_assessment || 'Evaluation completed. Check test metrics below.'}
        </Alert>
      )}

      {/* Metrics Grid */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <div className="p-3 bg-[#111821] border border-[#263341] rounded-lg">
          <span className="text-[11px] text-[#94A3B8] font-medium flex items-center gap-1.5">
            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
            Official Examples
          </span>
          <div className="text-lg font-bold font-mono text-[#E5E7EB] mt-1">
            {evaluation.official_cases_passed} / {evaluation.official_cases_evaluated}
          </div>
          <span className="text-[10px] text-[#94A3B8]">Ground truth passed</span>
        </div>

        <div className="p-3 bg-[#111821] border border-[#263341] rounded-lg">
          <span className="text-[11px] text-[#94A3B8] font-medium flex items-center gap-1.5">
            <Scale className="w-3.5 h-3.5 text-[#38BDF8]" />
            Differential Checks
          </span>
          <div className="text-lg font-bold font-mono text-[#E5E7EB] mt-1">
            {evaluation.differential_agreements}
          </div>
          <span className="text-[10px] text-[#94A3B8]">
            {evaluation.differential_mismatches} mismatch
            {evaluation.differential_mismatches !== 1 ? 'es' : ''}
          </span>
        </div>

        <div className="p-3 bg-[#111821] border border-[#263341] rounded-lg">
          <span className="text-[11px] text-[#94A3B8] font-medium flex items-center gap-1.5">
            <Terminal className="w-3.5 h-3.5 text-sky-400" />
            Compilation
          </span>
          <div className="text-lg font-bold font-mono text-[#E5E7EB] mt-1">
            {evaluation.compilation_errors === 0 ? 'Passed' : 'Failed'}
          </div>
          <span className="text-[10px] text-[#94A3B8]">
            {evaluation.compilation_errors} compiler errors
          </span>
        </div>

        <div className="p-3 bg-[#111821] border border-[#263341] rounded-lg">
          <span className="text-[11px] text-[#94A3B8] font-medium flex items-center gap-1.5">
            <Clock className="w-3.5 h-3.5 text-amber-400" />
            Runtime / Timeouts
          </span>
          <div className="text-lg font-bold font-mono text-[#E5E7EB] mt-1">
            {evaluation.runtime_errors + evaluation.timeouts}
          </div>
          <span className="text-[10px] text-[#94A3B8]">
            {evaluation.runtime_errors} aborts, {evaluation.timeouts} timeouts
          </span>
        </div>
      </div>

      {/* Compiler Diagnostics (if any) */}
      {evaluation.optimized_report && !evaluation.optimized_report.compiled && (
        <Card title="Compiler Diagnostic (Optimized Candidate)" className="border-rose-800/60">
          <pre className="p-3 bg-[#0B0F14] text-xs font-mono text-rose-300 rounded overflow-x-auto whitespace-pre-wrap">
            {evaluation.optimized_report.compiler_output}
          </pre>
        </Card>
      )}

      {/* Individual Test Cases Table */}
      {evaluation.case_evaluations && evaluation.case_evaluations.length > 0 && (
        <Card title={`Test Case Evaluations (${evaluation.case_evaluations.length})`}>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="border-b border-[#263341] text-[#94A3B8] font-mono text-[11px]">
                  <th className="py-2 px-3">Test Case</th>
                  <th className="py-2 px-3">Type</th>
                  <th className="py-2 px-3">Provenance</th>
                  <th className="py-2 px-3">Baseline</th>
                  <th className="py-2 px-3">Optimized</th>
                  <th className="py-2 px-3">Outcome</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#263341]/60 font-mono text-[11px]">
                {evaluation.case_evaluations.map((tc) => (
                  <tr key={tc.test_case_id} className="hover:bg-[#17212B]/40 transition-colors">
                    <td className="py-2.5 px-3">
                      <div className="font-semibold text-[#E5E7EB]">{tc.name}</div>
                      <span className="text-[10px] text-[#94A3B8]/80">{tc.test_case_id}</span>
                    </td>
                    <td className="py-2.5 px-3 text-[#94A3B8]">
                      {tc.category}
                    </td>
                    <td className="py-2.5 px-3">
                      <span
                        className={`px-1.5 py-0.5 rounded text-[10px] ${
                          tc.source === 'official_example'
                            ? 'bg-emerald-950/60 text-emerald-400 border border-emerald-800/60'
                            : 'bg-sky-950/60 text-sky-400 border border-sky-800/60'
                        }`}
                      >
                        {tc.source === 'official_example' ? 'Official Ground Truth' : 'AI Synthetic'}
                      </span>
                    </td>
                    <td className="py-2.5 px-3 text-[#E5E7EB]">
                      {tc.baseline_output !== null && tc.baseline_output !== undefined
                        ? String(tc.baseline_output)
                        : tc.baseline_status || '—'}
                    </td>
                    <td className="py-2.5 px-3 text-[#E5E7EB]">
                      {tc.optimized_output !== null && tc.optimized_output !== undefined
                        ? String(tc.optimized_output)
                        : tc.optimized_status || '—'}
                    </td>
                    <td className="py-2.5 px-3">
                      {tc.verdict === 'passed' ? (
                        <span className="inline-flex items-center gap-1 text-emerald-400 font-bold">
                          <Check className="w-3.5 h-3.5" /> Passed
                        </span>
                      ) : tc.verdict === 'differential_agreement' ? (
                        <span className="inline-flex items-center gap-1 text-[#38BDF8]">
                          <Scale className="w-3.5 h-3.5" /> Agreed
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 text-rose-400 font-bold">
                          <XCircle className="w-3.5 h-3.5" /> {tc.verdict}
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </div>
  )
}
