import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Search, Sparkles, Code2, ShieldCheck, RefreshCw, ArrowRight } from 'lucide-react'
import { Button } from '../ui/Button'
import { Badge } from '../ui/Badge'
import { Card } from '../ui/Card'

interface FeaturedProblem {
  id: number
  title: string
  difficulty: 'Easy' | 'Medium' | 'Hard'
  tags: string[]
}

const FEATURED_PROBLEMS: FeaturedProblem[] = [
  { id: 1, title: 'Two Sum', difficulty: 'Easy', tags: ['Array', 'Hash Table'] },
  { id: 2, title: 'Add Two Numbers', difficulty: 'Medium', tags: ['Linked List', 'Math'] },
  { id: 20, title: 'Valid Parentheses', difficulty: 'Easy', tags: ['String', 'Stack'] },
  { id: 21, title: 'Merge Two Sorted Lists', difficulty: 'Easy', tags: ['Linked List', 'Recursion'] },
  { id: 53, title: 'Maximum Subarray', difficulty: 'Medium', tags: ['Array', 'Divide and Conquer', 'DP'] },
  { id: 70, title: 'Climbing Stairs', difficulty: 'Easy', tags: ['Math', 'Dynamic Programming'] },
]

export const ProblemDiscovery: React.FC = () => {
  const [problemId, setProblemId] = useState('')
  const [error, setError] = useState<string | null>(null)
  const navigate = useNavigate()

  const handleLookup = (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    const num = parseInt(problemId.trim(), 10)
    if (isNaN(num) || num <= 0) {
      setError('Please enter a valid positive integer problem ID.')
      return
    }
    navigate(`/problems/${num}`)
  }

  const handleSelectFeatured = (id: number) => {
    navigate(`/problems/${id}`)
  }

  return (
    <div className="max-w-5xl mx-auto space-y-8 py-6">
      {/* Hero Section */}
      <div className="text-center space-y-4">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-sky-950/60 border border-sky-800/60 text-[#38BDF8] text-xs font-mono">
          <Sparkles className="w-3.5 h-3.5" />
          <span>Agentic LangGraph + Gemini Flash + C++17 Execution</span>
        </div>
        <h1 className="text-3xl sm:text-5xl font-extrabold tracking-tight text-[#E5E7EB]">
          Algorithmic Solving with{' '}
          <span className="text-transparent bg-clip-text bg-gradient-to-r from-[#38BDF8] to-sky-400">
            Real C++ Verification
          </span>
        </h1>
        <p className="max-w-2xl mx-auto text-sm sm:text-base text-[#94A3B8] leading-relaxed">
          LeetForge fetches authentic LeetCode problems, synthesizes both brute-force and optimized C++17 solutions, generates differential test cases, and runs self-reflection repair loops against real compiler and execution output.
        </p>

        {/* Primary Search / Lookup Box */}
        <div className="max-w-md mx-auto pt-2">
          <form onSubmit={handleLookup} className="flex gap-2">
            <div className="relative flex-1">
              <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-[#94A3B8]" />
              <input
                type="number"
                min="1"
                placeholder="Enter LeetCode Problem # (e.g. 1)"
                value={problemId}
                onChange={(e) => {
                  setProblemId(e.target.value)
                  if (error) setError(null)
                }}
                className="w-full pl-10 pr-3 py-2.5 text-sm rounded-lg bg-[#111821] border border-[#263341] text-[#E5E7EB] placeholder-[#94A3B8] focus:outline-none focus:border-[#38BDF8] focus:ring-1 focus:ring-[#38BDF8] transition-all shadow-inner"
              />
            </div>
            <Button type="submit" variant="primary" size="md">
              Inspect Problem
            </Button>
          </form>
          {error && <p className="text-xs text-rose-400 mt-2 text-left">{error}</p>}
        </div>
      </div>

      {/* Featured / Verified Problems */}
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-base font-semibold text-[#E5E7EB]">
            Common LeetCode Problems
          </h2>
          <span className="text-xs text-[#94A3B8]">
            Click any problem to open its workspace
          </span>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {FEATURED_PROBLEMS.map((problem) => (
            <div
              key={problem.id}
              onClick={() => handleSelectFeatured(problem.id)}
              className="group p-4 bg-[#111821] hover:bg-[#17212B] border border-[#263341] hover:border-[#38BDF8]/60 rounded-xl cursor-pointer transition-all duration-150 flex flex-col justify-between space-y-3 shadow-sm hover:shadow"
            >
              <div className="flex items-start justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className="text-xs font-mono font-bold text-[#38BDF8]">
                    #{problem.id}
                  </span>
                  <h3 className="text-sm font-semibold text-[#E5E7EB] group-hover:text-[#38BDF8] transition-colors">
                    {problem.title}
                  </h3>
                </div>
                <Badge
                  variant={
                    problem.difficulty.toLowerCase() as 'easy' | 'medium' | 'hard'
                  }
                  size="sm"
                >
                  {problem.difficulty}
                </Badge>
              </div>

              <div className="flex items-center justify-between pt-1 border-t border-[#263341]/60">
                <div className="flex flex-wrap gap-1">
                  {problem.tags.slice(0, 2).map((tag) => (
                    <span
                      key={tag}
                      className="text-[10px] px-2 py-0.5 rounded bg-[#17212B] text-[#94A3B8] border border-[#263341]"
                    >
                      {tag}
                    </span>
                  ))}
                </div>
                <ArrowRight className="w-4 h-4 text-[#94A3B8] group-hover:text-[#38BDF8] group-hover:translate-x-0.5 transition-all" />
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Architecture Highlights */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 pt-4 border-t border-[#263341]">
        <Card title="Dual Candidate Strategy" className="bg-[#111821]/60">
          <div className="flex items-start gap-3">
            <div className="p-2 rounded-lg bg-sky-950/60 border border-sky-800/60 text-[#38BDF8] shrink-0">
              <Code2 className="w-5 h-5" />
            </div>
            <p className="text-xs text-[#94A3B8] leading-relaxed">
              Generates both an unverified baseline (brute-force) and an optimized algorithm for algorithmic comparison and differential evaluation.
            </p>
          </div>
        </Card>

        <Card title="C++17 Test Harnesses" className="bg-[#111821]/60">
          <div className="flex items-start gap-3">
            <div className="p-2 rounded-lg bg-emerald-950/60 border border-emerald-800/60 text-emerald-400 shrink-0">
              <ShieldCheck className="w-5 h-5" />
            </div>
            <p className="text-xs text-[#94A3B8] leading-relaxed">
              Synthesizes official examples and edge-case suites, compiles solutions using GCC, and measures differential agreement under a subprocess sandbox.
            </p>
          </div>
        </Card>

        <Card title="LangGraph Self-Correction" className="bg-[#111821]/60">
          <div className="flex items-start gap-3">
            <div className="p-2 rounded-lg bg-amber-950/60 border border-amber-800/60 text-amber-400 shrink-0">
              <RefreshCw className="w-5 h-5" />
            </div>
            <p className="text-xs text-[#94A3B8] leading-relaxed">
              Analyzes execution errors, feeds structured diagnostics to Gemini reflection prompts, and applies bounded iterative self-repair with rollback protection.
            </p>
          </div>
        </Card>
      </div>
    </div>
  )
}
