import React from 'react'
import type { EvaluationSummary } from '../../api/types'
import { Card } from '../ui/Card'
import { Alert } from '../ui/Alert'
import {
  CheckCircle2,
  XCircle,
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
          <div className="w-6 h-6 rounded-full border-2 border-success border-t-transparent animate-spin" />
          <p className="text-xs text-muted font-mono">
            Compiling candidates with g++ and executing differential harness...
          </p>
        </div>
      </Card>
    )
  }

  if (!evaluation) {
    return (
      <Card title="Evaluation & Verification">
        <div className="flex flex-col items-center justify-center p-8 text-center space-y-2">
          <ShieldCheck className="w-8 h-8 text-subtle" />
          <p className="text-sm text-text font-medium">No execution results</p>
          <p className="text-xs text-muted max-w-sm">
            Run a solve job to compile candidates, evaluate official examples, and test differential agreement.
          </p>
        </div>
      </Card>
    )
  }

  const isExecutionDisabled = evaluation.overall_verdict === 'not_performed'
  const isUnsupported = evaluation.overall_verdict === 'unsupported'
  const isRemoteSandbox = evaluation.execution_backend === 'judge0'
  const allOfficialPassed =
    !isExecutionDisabled &&
    !isUnsupported &&
    evaluation.official_cases_evaluated > 0 &&
    evaluation.official_cases_passed === evaluation.official_cases_evaluated

  return (
    <div className="space-y-4">
      {/* Top Banner with Strict Truth In Labeling Notice */}
      {isExecutionDisabled ? (
        <Alert
          variant="info"
          title="Verification Not Performed — Code Execution Disabled"
        >
          {evaluation.confidence_assessment ||
            'Local C++ code execution is disabled on the server (ENABLE_CODE_EXECUTION=false). AI solutions were generated using Gemini, but compilation and automated test case verification were skipped.'}
        </Alert>
      ) : isUnsupported ? (
        <Alert
          variant="warning"
          title="Problem Signature Unsupported for Execution"
        >
          {evaluation.confidence_assessment ||
            'This problem signature or data structure is not currently supported for automated harness execution.'}
        </Alert>
      ) : allOfficialPassed ? (
        <Alert
          variant="success"
          title={isRemoteSandbox ? 'Official Example Verification Passed (Judge0 Isolated Sandbox)' : 'Official Example Verification Passed'}
        >
          Passed all {evaluation.official_cases_passed} available official LeetCode examples{isRemoteSandbox ? ' in the Judge0 isolated sandbox' : ''}. Correctness on unseen inputs or extreme edge constraints is not guaranteed.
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
        <div className="p-3 bg-surface border border-divider rounded-lg">
          <span className="text-[11px] text-muted font-medium flex items-center gap-1.5">
            <CheckCircle2 className="w-3.5 h-3.5 text-success" />
            Official Examples
          </span>
          <div className="text-lg font-bold font-mono text-text mt-1">
            {isExecutionDisabled ? 'Skipped' : isUnsupported ? 'Unsupported' : `${evaluation.official_cases_passed} / ${evaluation.official_cases_evaluated}`}
          </div>
          <span className="text-[10px] text-subtle">
            {isExecutionDisabled ? 'Execution disabled' : isUnsupported ? 'Signature unsupported' : 'Ground truth passed'}
          </span>
        </div>

        <div className="p-3 bg-surface border border-divider rounded-lg">
          <span className="text-[11px] text-muted font-medium flex items-center gap-1.5">
            <Scale className="w-3.5 h-3.5 text-action" />
            Differential Checks
          </span>
          <div className="text-lg font-bold font-mono text-text mt-1">
            {isExecutionDisabled ? 'Skipped' : isUnsupported ? 'Unsupported' : evaluation.differential_agreements}
          </div>
          <span className="text-[10px] text-subtle">
            {isExecutionDisabled
              ? 'Not evaluated'
              : isUnsupported
              ? 'Harness unsupported'
              : `${evaluation.differential_mismatches} mismatch${evaluation.differential_mismatches !== 1 ? 'es' : ''}`}
          </span>
        </div>

        <div className="p-3 bg-surface border border-divider rounded-lg">
          <span className="text-[11px] text-muted font-medium flex items-center gap-1.5">
            <Terminal className="w-3.5 h-3.5 text-action" />
            Compilation
          </span>
          <div className="text-lg font-bold font-mono text-text mt-1">
            {isExecutionDisabled ? 'Skipped' : isUnsupported ? 'Unsupported' : evaluation.compilation_errors === 0 ? 'Passed' : 'Failed'}
          </div>
          <span className="text-[10px] text-subtle">
            {isExecutionDisabled
              ? 'g++ not invoked'
              : isUnsupported
              ? 'Not compiled'
              : isRemoteSandbox && evaluation.compilation_errors === 0
              ? 'Judge0 C++17'
              : `${evaluation.compilation_errors} compiler error${evaluation.compilation_errors !== 1 ? 's' : ''}`}
          </span>
        </div>

        <div className="p-3 bg-surface border border-divider rounded-lg">
          <span className="text-[11px] text-muted font-medium flex items-center gap-1.5">
            <Clock className="w-3.5 h-3.5 text-warning" />
            Runtime / Timeouts
          </span>
          <div className="text-lg font-bold font-mono text-text mt-1">
            {isExecutionDisabled ? '0' : isUnsupported ? '—' : evaluation.runtime_errors + evaluation.timeouts}
          </div>
          <span className="text-[10px] text-subtle">
            {isExecutionDisabled
              ? '0 aborts, 0 timeouts'
              : isUnsupported
              ? 'Not executed'
              : `${evaluation.runtime_errors} aborts, ${evaluation.timeouts} timeouts`}
          </span>
        </div>
      </div>

      {/* Compiler Diagnostics (if any) */}
      {evaluation.optimized_report && !evaluation.optimized_report.compiled && (
        <Card title="Compiler Diagnostic (Optimized Candidate)" className="border-failure/40">
          <pre className="p-3 bg-canvas text-xs font-mono text-failure rounded overflow-x-auto whitespace-pre-wrap">
            {evaluation.optimized_report.compiler_output}
          </pre>
        </Card>
      )}

      {/* Individual Test Cases Table */}
      {evaluation.case_evaluations && evaluation.case_evaluations.length > 0 && (
        <Card title={`Test Case Evaluations (${evaluation.case_evaluations.length})`}>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse min-w-[580px]">
              <thead>
                <tr className="border-b border-divider text-subtle font-mono text-[11px] whitespace-nowrap">
                  <th className="py-2 px-3">Test Case</th>
                  <th className="py-2 px-3">Type</th>
                  <th className="py-2 px-3">Provenance</th>
                  <th className="py-2 px-3">Baseline</th>
                  <th className="py-2 px-3">Optimized</th>
                  <th className="py-2 px-3">Outcome</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-divider font-mono text-[11px]">
                {evaluation.case_evaluations.map((tc) => (
                  <tr key={tc.test_case_id} className="hover:bg-surface-hover transition-colors">
                    <td className="py-2.5 px-3">
                      <div className="font-semibold text-text">{tc.name}</div>
                      <span className="text-[10px] text-subtle">{tc.test_case_id}</span>
                    </td>
                    <td className="py-2.5 px-3 text-muted">
                      {tc.category}
                    </td>
                    <td className="py-2.5 px-3">
                      <span
                        className={`px-1.5 py-0.5 rounded text-[10px] ${
                          tc.source === 'official_example'
                            ? 'bg-success/12 text-success border border-success/30'
                            : 'bg-action/12 text-action border border-action/30'
                        }`}
                      >
                        {tc.source === 'official_example' ? 'Official Ground Truth' : 'AI Synthetic'}
                      </span>
                    </td>
                    <td className="py-2.5 px-3 text-text">
                      {tc.baseline_output !== null && tc.baseline_output !== undefined
                        ? String(tc.baseline_output)
                        : tc.baseline_status || '—'}
                    </td>
                    <td className="py-2.5 px-3 text-text">
                      {tc.optimized_output !== null && tc.optimized_output !== undefined
                        ? String(tc.optimized_output)
                        : tc.optimized_status || '—'}
                    </td>
                    <td className="py-2.5 px-3">
                      {tc.verdict === 'passed' ? (
                        <span className="inline-flex items-center gap-1 text-success font-semibold">
                          <Check className="w-3.5 h-3.5" /> Passed
                        </span>
                      ) : tc.verdict === 'differential_agreement' ? (
                        <span className="inline-flex items-center gap-1 text-action">
                          <Scale className="w-3.5 h-3.5" /> Agreed
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 text-failure font-semibold">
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
