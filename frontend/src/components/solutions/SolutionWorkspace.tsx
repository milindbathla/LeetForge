import React, { useState } from 'react'
import type { SolutionGenerationResult, AlgorithmSolution } from '../../api/types'
import { CodeViewer } from './CodeViewer'
import { Badge } from '../ui/Badge'
import { Card } from '../ui/Card'
import { Clock, HardDrive, Layers, ShieldAlert, Sparkles, FileCode, ChevronDown } from 'lucide-react'

export interface SolutionWorkspaceProps {
  solutions: SolutionGenerationResult | null
  isLoading?: boolean
  isProblemCollapsed?: boolean
}

type TabType = 'optimized' | 'brute_force' | 'comparison'

export const SolutionWorkspace: React.FC<SolutionWorkspaceProps> = ({
  solutions,
  isLoading = false,
  isProblemCollapsed = false,
}) => {
  const [activeTab, setActiveTab] = useState<TabType>('optimized')
  const [comparisonLayout, setComparisonLayout] = useState<'split' | 'stacked'>('split')

  if (isLoading) {
    return (
      <Card title="Generating C++17 Solutions...">
        <div className="flex flex-col items-center justify-center p-8 space-y-3">
          <div className="w-6 h-6 rounded-full border-2 border-action border-t-transparent animate-spin" />
          <p className="text-xs text-muted font-mono">
            Formulating candidate algorithms and C++17 implementations...
          </p>
        </div>
      </Card>
    )
  }

  if (!solutions) {
    return (
      <Card title="Solutions">
        <div className="flex flex-col items-center justify-center p-8 text-center space-y-3">
          <div className="w-10 h-10 rounded bg-canvas border border-divider flex items-center justify-center text-subtle">
            <FileCode className="w-5 h-5" />
          </div>
          <p className="text-sm text-text font-medium">No solutions generated yet</p>
          <p className="text-xs text-muted max-w-sm leading-relaxed">
            Select <strong>Solve with AI</strong> above to synthesize baseline and optimized C++17 implementations and run evaluation harnesses.
          </p>
        </div>
      </Card>
    )
  }

  const { brute_force, optimized } = solutions

  const renderCandidateMetadata = (candidate: AlgorithmSolution, typeLabel: string) => {
    return (
      <div className="space-y-2 mb-3">
        {/* Compact Telemetry Strip */}
        <div className="flex flex-wrap items-center justify-between gap-2.5 p-2.5 bg-canvas border border-divider rounded-lg">
          <div className="flex flex-wrap items-center gap-2 sm:gap-3">
            <div className="flex items-center gap-2">
              <span className="text-xs font-mono text-action font-semibold">
                {typeLabel}
              </span>
              <span className="text-divider hidden sm:inline">•</span>
              <h4 className="text-xs sm:text-sm font-semibold text-text">
                {candidate.approach_name}
              </h4>
            </div>

            <div className="flex items-center gap-2.5 text-xs text-muted border-l border-divider pl-2.5">
              <span className="flex items-center gap-1 font-mono text-[11px] sm:text-xs">
                <Clock className="w-3.5 h-3.5 text-action" />
                Time: <strong className="text-text">{candidate.time_complexity}</strong>
              </span>
              <span className="flex items-center gap-1 font-mono text-[11px] sm:text-xs">
                <HardDrive className="w-3.5 h-3.5 text-success" />
                Space: <strong className="text-text">{candidate.space_complexity}</strong>
              </span>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {candidate.key_data_structures.length > 0 && (
              <div className="hidden md:flex items-center gap-1">
                <Layers className="w-3 h-3 text-subtle" />
                {candidate.key_data_structures.slice(0, 2).map((ds, idx) => (
                  <span
                    key={idx}
                    className="font-mono text-[10px] px-1.5 py-0.5 rounded bg-surface text-action border border-divider"
                  >
                    {ds}
                  </span>
                ))}
              </div>
            )}
            <span className="inline-flex items-center gap-1 text-warning text-[10px] font-mono" title="Complexity claims are LLM estimates">
              <ShieldAlert className="w-3 h-3" />
              <span className="hidden sm:inline">Model estimate</span>
            </span>
          </div>
        </div>

        {/* Collapsible Details: Explanation & Edge Cases */}
        <details className="group bg-canvas border border-divider rounded-lg overflow-hidden text-xs">
          <summary className="flex items-center justify-between px-3 py-1.5 cursor-pointer text-subtle hover:text-text font-medium select-none text-[11px] bg-surface/40 hover:bg-surface/70 transition-colors">
            <span className="flex items-center gap-1.5">
              <Sparkles className="w-3 h-3 text-warning" />
              <span>Algorithm breakdown & edge cases handled</span>
              {candidate.edge_cases_handled.length > 0 && (
                <span className="text-[10px] font-mono text-muted">
                  ({candidate.edge_cases_handled.length} edge cases)
                </span>
              )}
            </span>
            <ChevronDown className="w-3.5 h-3.5 text-subtle transition-transform group-open:rotate-180" />
          </summary>
          <div className="p-3 space-y-2 border-t border-divider">
            <p className="whitespace-pre-wrap text-muted leading-relaxed font-sans">{candidate.explanation}</p>
            {candidate.edge_cases_handled.length > 0 && (
              <div className="pt-2 border-t border-divider/60">
                <span className="font-semibold text-muted text-[11px] block mb-1">
                  Edge cases verified by candidate:
                </span>
                <ul className="list-disc pl-4 space-y-0.5 text-[11px] text-muted">
                  {candidate.edge_cases_handled.map((edge, idx) => (
                    <li key={idx} className="leading-tight">
                      {edge}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        </details>
      </div>
    )
  }

  return (
    <Card noPadding className="space-y-0">
      {/* Tab Navigation Header */}
      <div className="flex flex-wrap items-center justify-between border-b border-divider bg-surface-card px-3 py-2 gap-2">
        <div className="flex items-center gap-1 p-0.5 rounded bg-canvas border border-divider overflow-x-auto scrollbar-none max-w-full">
          <button
            onClick={() => setActiveTab('optimized')}
            className={`flex items-center gap-1.5 px-2 sm:px-3 py-1 rounded text-xs font-medium transition-colors cursor-pointer shrink-0 whitespace-nowrap ${
              activeTab === 'optimized'
                ? 'bg-surface text-action font-semibold border border-divider shadow-xs'
                : 'text-muted hover:text-text hover:bg-surface/50'
            }`}
          >
            <span className="w-1.5 h-1.5 rounded-full bg-success" />
            <span>Optimized</span>
          </button>
          <button
            onClick={() => setActiveTab('brute_force')}
            className={`flex items-center gap-1.5 px-2 sm:px-3 py-1 rounded text-xs font-medium transition-colors cursor-pointer shrink-0 whitespace-nowrap ${
              activeTab === 'brute_force'
                ? 'bg-surface text-action font-semibold border border-divider shadow-xs'
                : 'text-muted hover:text-text hover:bg-surface/50'
            }`}
          >
            <span className="w-1.5 h-1.5 rounded-full bg-action" />
            <span>Brute force</span>
          </button>
          <button
            onClick={() => setActiveTab('comparison')}
            className={`px-2 sm:px-3 py-1 rounded text-xs font-medium transition-colors cursor-pointer shrink-0 whitespace-nowrap ${
              activeTab === 'comparison'
                ? 'bg-surface text-action font-semibold border border-divider shadow-xs'
                : 'text-muted hover:text-text hover:bg-surface/50'
            }`}
          >
            Side-by-side
          </button>
        </div>

        <div className="flex items-center gap-2">
          {activeTab === 'comparison' && (
            <div className="flex items-center gap-1 p-0.5 rounded bg-canvas border border-divider text-[11px] font-mono">
              <button
                onClick={() => setComparisonLayout('split')}
                className={`px-2 py-0.5 rounded transition-colors cursor-pointer ${
                  comparisonLayout === 'split'
                    ? 'bg-surface text-action border border-divider'
                    : 'text-subtle hover:text-text'
                }`}
                title="Split editors into two columns"
              >
                Split
              </button>
              <button
                onClick={() => setComparisonLayout('stacked')}
                className={`px-2 py-0.5 rounded transition-colors cursor-pointer ${
                  comparisonLayout === 'stacked'
                    ? 'bg-surface text-action border border-divider'
                    : 'text-subtle hover:text-text'
                }`}
                title="Stack editors vertically"
              >
                Stacked
              </button>
            </div>
          )}
          <Badge variant="accent" size="sm">
            C++17 candidates
          </Badge>
        </div>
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
            <div
              className={`grid gap-4 ${
                comparisonLayout === 'stacked'
                  ? 'grid-cols-1'
                  : isProblemCollapsed
                  ? 'grid-cols-1 lg:grid-cols-2'
                  : 'grid-cols-1 xl:grid-cols-2'
              }`}
            >
              <div>
                <div className="flex items-center justify-between pb-2">
                  <span className="text-xs font-semibold font-mono text-action">
                    Brute force ({brute_force.time_complexity})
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
                  <span className="text-xs font-semibold font-mono text-success">
                    Optimized ({optimized.time_complexity})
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

