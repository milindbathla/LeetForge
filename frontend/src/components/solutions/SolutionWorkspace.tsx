import React, { useState } from 'react'
import type { SolutionGenerationResult, AlgorithmSolution } from '../../api/types'
import { CodeViewer } from './CodeViewer'
import { Badge } from '../ui/Badge'
import { Card } from '../ui/Card'
import { Clock, HardDrive, Layers, ShieldAlert, Sparkles, FileCode } from 'lucide-react'

export interface SolutionWorkspaceProps {
  solutions: SolutionGenerationResult | null
  isLoading?: boolean
}

type TabType = 'optimized' | 'brute_force' | 'comparison'

export const SolutionWorkspace: React.FC<SolutionWorkspaceProps> = ({
  solutions,
  isLoading = false,
}) => {
  const [activeTab, setActiveTab] = useState<TabType>('optimized')

  if (isLoading) {
    return (
      <Card title="Generating C++17 Solutions...">
        <div className="flex flex-col items-center justify-center p-8 space-y-3">
          <div className="w-8 h-8 rounded-full border-2 border-sky-400 border-t-transparent animate-spin" />
          <p className="text-xs text-[#94A3B8] font-mono">
            Gemini is formulating algorithmic candidates and C++ starter templates...
          </p>
        </div>
      </Card>
    )
  }

  if (!solutions) {
    return (
      <Card title="Solutions">
        <div className="flex flex-col items-center justify-center p-8 text-center space-y-3">
          <div className="w-10 h-10 rounded-full bg-[#17212B] flex items-center justify-center text-[#94A3B8]">
            <FileCode className="w-5 h-5" />
          </div>
          <p className="text-sm text-[#E5E7EB] font-medium">No Solutions Generated Yet</p>
          <p className="text-xs text-[#94A3B8] max-w-sm leading-relaxed">
            Click <strong>Solve with AI</strong> above to invoke Gemini Flash, synthesize baseline & optimized C++17 implementations, and run local test harnesses.
          </p>
        </div>
      </Card>
    )
  }

  const { brute_force, optimized } = solutions

  const renderCandidateMetadata = (candidate: AlgorithmSolution, typeLabel: string) => {
    return (
      <div className="space-y-4 mb-4">
        <div className="flex flex-wrap items-center justify-between gap-3 p-3 bg-[#0B0F14] border border-[#263341] rounded-lg">
          <div>
            <div className="flex items-center gap-2">
              <span className="text-xs font-mono uppercase tracking-wider text-[#38BDF8] font-bold">
                {typeLabel}
              </span>
              <h4 className="text-sm font-semibold text-[#E5E7EB]">
                {candidate.approach_name}
              </h4>
            </div>
            <div className="flex items-center gap-3 mt-1.5 text-xs text-[#94A3B8]">
              <span className="flex items-center gap-1 font-mono">
                <Clock className="w-3.5 h-3.5 text-sky-400" />
                Time: <strong className="text-[#E5E7EB]">{candidate.time_complexity}</strong>
              </span>
              <span className="flex items-center gap-1 font-mono">
                <HardDrive className="w-3.5 h-3.5 text-emerald-400" />
                Space: <strong className="text-[#E5E7EB]">{candidate.space_complexity}</strong>
              </span>
            </div>
          </div>

          <div className="text-[11px] text-[#94A3B8] max-w-xs text-right hidden sm:block">
            <span className="inline-flex items-center gap-1 text-amber-400/90 font-medium">
              <ShieldAlert className="w-3.5 h-3.5" />
              Model Analysis
            </span>
            <p className="text-[10px] text-[#94A3B8] leading-tight">
              Complexity claims are LLM-provided estimates, not formal empirical proofs.
            </p>
          </div>
        </div>

        {/* Data Structures & Edge Cases */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
          {candidate.key_data_structures.length > 0 && (
            <div className="p-2.5 rounded bg-[#17212B]/40 border border-[#263341] space-y-1">
              <span className="font-semibold text-[#94A3B8] flex items-center gap-1.5">
                <Layers className="w-3.5 h-3.5 text-[#38BDF8]" />
                Key Data Structures
              </span>
              <div className="flex flex-wrap gap-1 pt-0.5">
                {candidate.key_data_structures.map((ds, idx) => (
                  <span
                    key={idx}
                    className="font-mono text-[10px] px-2 py-0.5 rounded bg-[#111821] text-[#38BDF8] border border-[#263341]"
                  >
                    {ds}
                  </span>
                ))}
              </div>
            </div>
          )}

          {candidate.edge_cases_handled.length > 0 && (
            <div className="p-2.5 rounded bg-[#17212B]/40 border border-[#263341] space-y-1">
              <span className="font-semibold text-[#94A3B8] flex items-center gap-1.5">
                <Sparkles className="w-3.5 h-3.5 text-amber-400" />
                Edge Cases Handled
              </span>
              <ul className="list-disc pl-4 space-y-0.5 text-[11px] text-[#94A3B8]">
                {candidate.edge_cases_handled.slice(0, 3).map((edge, idx) => (
                  <li key={idx} className="leading-tight">
                    {edge}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>

        {/* Explanation */}
        <div className="p-3 bg-[#111821] border border-[#263341] rounded-lg text-xs leading-relaxed text-[#E5E7EB] space-y-1">
          <span className="font-semibold text-[#94A3B8] uppercase tracking-wider text-[10px]">
            Algorithm Breakdown
          </span>
          <p className="pt-1 whitespace-pre-wrap">{candidate.explanation}</p>
        </div>
      </div>
    )
  }

  return (
    <Card noPadding className="space-y-0">
      {/* Tab Navigation Header */}
      <div className="flex items-center justify-between border-b border-[#263341] bg-[#17212B]/40 px-3 py-2">
        <div className="flex items-center gap-1 p-0.5 rounded-lg bg-[#0B0F14] border border-[#263341]">
          <button
            onClick={() => setActiveTab('optimized')}
            className={`px-3 py-1.5 rounded-md text-xs font-medium transition-colors cursor-pointer ${
              activeTab === 'optimized'
                ? 'bg-[#38BDF8] text-[#0B0F14] font-semibold'
                : 'text-[#94A3B8] hover:text-[#E5E7EB]'
            }`}
          >
            Optimized
          </button>
          <button
            onClick={() => setActiveTab('brute_force')}
            className={`px-3 py-1.5 rounded-md text-xs font-medium transition-colors cursor-pointer ${
              activeTab === 'brute_force'
                ? 'bg-[#38BDF8] text-[#0B0F14] font-semibold'
                : 'text-[#94A3B8] hover:text-[#E5E7EB]'
            }`}
          >
            Brute Force
          </button>
          <button
            onClick={() => setActiveTab('comparison')}
            className={`px-3 py-1.5 rounded-md text-xs font-medium transition-colors cursor-pointer hidden sm:block ${
              activeTab === 'comparison'
                ? 'bg-[#38BDF8] text-[#0B0F14] font-semibold'
                : 'text-[#94A3B8] hover:text-[#E5E7EB]'
            }`}
          >
            Side-by-Side
          </button>
        </div>

        <Badge variant="accent" size="sm">
          C++17 Candidates
        </Badge>
      </div>

      <div className="p-4">
        {activeTab === 'optimized' && (
          <div>
            {renderCandidateMetadata(optimized, 'Optimized')}
            <CodeViewer
              code={optimized.code}
              title="Optimized Implementation"
              height="400px"
            />
          </div>
        )}

        {activeTab === 'brute_force' && (
          <div>
            {renderCandidateMetadata(brute_force, 'Brute Force Baseline')}
            <CodeViewer
              code={brute_force.code}
              title="Brute Force Baseline"
              height="400px"
            />
          </div>
        )}

        {activeTab === 'comparison' && (
          <div className="space-y-4">
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              <div>
                <div className="flex items-center justify-between pb-2">
                  <span className="text-xs font-bold font-mono text-[#38BDF8]">
                    BRUTE FORCE ({brute_force.time_complexity})
                  </span>
                </div>
                <CodeViewer
                  code={brute_force.code}
                  title={brute_force.approach_name}
                  height="450px"
                />
              </div>
              <div>
                <div className="flex items-center justify-between pb-2">
                  <span className="text-xs font-bold font-mono text-emerald-400">
                    OPTIMIZED ({optimized.time_complexity})
                  </span>
                </div>
                <CodeViewer
                  code={optimized.code}
                  title={optimized.approach_name}
                  height="450px"
                />
              </div>
            </div>
          </div>
        )}
      </div>
    </Card>
  )
}
