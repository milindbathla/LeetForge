import React, { useState, useRef, useEffect, useCallback, useLayoutEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Search,
  Code2,
  ShieldCheck,
  RefreshCw,
  ArrowRight,
  ChevronLeft,
  ChevronRight,
} from 'lucide-react'
import { Button } from '../ui/Button'
import { Badge } from '../ui/Badge'
import {
  type FeaturedProblem,
  selectRandomBenchmarkProblems,
} from './benchmarkPool'

const GAP_PIXELS = 16

export const ProblemDiscovery: React.FC = () => {
  const [problemId, setProblemId] = useState('')
  const [error, setError] = useState<string | null>(null)

  // Exactly 6 randomly chosen problems, stable throughout the page visit
  const [problems] = useState<FeaturedProblem[]>(() => selectRandomBenchmarkProblems())

  // Finite, non-circular carousel starts at index 0
  const [currentIndex, setCurrentIndex] = useState(0)
  const [isHovered, setIsHovered] = useState(false)
  const [isFocused, setIsFocused] = useState(false)
  const [isInteracting, setIsInteracting] = useState(false)
  const [timerResetKey, setTimerResetKey] = useState(0)
  const [visibleCount, setVisibleCount] = useState<number>(() => {
    if (typeof window === 'undefined') return 3
    if (window.innerWidth >= 1024) return 3
    if (window.innerWidth >= 640) return 2
    return 1
  })
  const [reducedMotion, setReducedMotion] = useState(() => {
    if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') {
      return false
    }
    return window.matchMedia('(prefers-reduced-motion: reduce)').matches
  })
  const [cardWidth, setCardWidth] = useState<number>(0)
  const [hoveredCardId, setHoveredCardId] = useState<number | null>(null)

  const viewportRef = useRef<HTMLDivElement>(null)
  const trackRef = useRef<HTMLDivElement>(null)
  const cardMeasureRef = useRef<HTMLDivElement>(null)
  const touchStartXRef = useRef<number | null>(null)
  const touchDeltaXRef = useRef<number>(0)
  const navigate = useNavigate()

  // Calculate the maximum valid start index so we never scroll into blank space
  const maxIndex = Math.max(0, problems.length - visibleCount)

  // Listen to prefers-reduced-motion changes if supported
  useEffect(() => {
    if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') {
      return
    }
    const mq = window.matchMedia('(prefers-reduced-motion: reduce)')
    const handler = (e: MediaQueryListEvent) => setReducedMotion(e.matches)
    if (typeof mq.addEventListener === 'function') {
      mq.addEventListener('change', handler)
      return () => mq.removeEventListener('change', handler)
    }
  }, [])

  // Responsive card dimension & visible count measurement
  const updateCardDimensions = useCallback(() => {
    if (typeof window !== 'undefined') {
      const count = window.innerWidth >= 1024 ? 3 : window.innerWidth >= 640 ? 2 : 1
      setVisibleCount(count)
    }
    if (cardMeasureRef.current) {
      const w = cardMeasureRef.current.getBoundingClientRect().width
      if (w > 0) {
        setCardWidth(w)
      }
    }
  }, [])

  useLayoutEffect(() => {
    const handleInitialMeasure = () => {
      if (cardMeasureRef.current) {
        const w = cardMeasureRef.current.getBoundingClientRect().width
        if (w > 0) {
          setCardWidth(w)
        }
      }
    }
    const rafId = requestAnimationFrame(handleInitialMeasure)
    window.addEventListener('resize', updateCardDimensions)
    return () => {
      cancelAnimationFrame(rafId)
      window.removeEventListener('resize', updateCardDimensions)
    }
  }, [updateCardDimensions])

  // Step-based automatic advance with 3.5s stationary intervals
  // Stops automatically once the final card is reached (currentIndex >= maxIndex)
  useEffect(() => {
    if (
      reducedMotion ||
      isHovered ||
      isFocused ||
      isInteracting ||
      currentIndex >= maxIndex
    ) {
      return
    }

    const timer = setTimeout(() => {
      setCurrentIndex((prev) => (prev < maxIndex ? prev + 1 : prev))
    }, 3500)

    return () => clearTimeout(timer)
  }, [
    currentIndex,
    maxIndex,
    isHovered,
    isFocused,
    isInteracting,
    timerResetKey,
    reducedMotion,
  ])

  // Finite boundary navigation
  const isAtStart = currentIndex === 0
  const isAtEnd = currentIndex >= maxIndex

  const handleNext = () => {
    if (isAtEnd) return
    setCurrentIndex((prev) => Math.min(prev + 1, maxIndex))
    setTimerResetKey((prev) => prev + 1)
  }

  const handlePrev = () => {
    if (isAtStart) return
    setCurrentIndex((prev) => Math.max(prev - 1, 0))
    setTimerResetKey((prev) => prev + 1)
  }

  // Touch swipe support for mobile
  const handleTouchStart = (e: React.TouchEvent) => {
    touchStartXRef.current = e.touches[0].clientX
    touchDeltaXRef.current = 0
    setIsInteracting(true)
  }

  const handleTouchMove = (e: React.TouchEvent) => {
    if (touchStartXRef.current === null) return
    touchDeltaXRef.current = e.touches[0].clientX - touchStartXRef.current
  }

  const handleTouchEnd = () => {
    setIsInteracting(false)
    if (Math.abs(touchDeltaXRef.current) > 40) {
      if (touchDeltaXRef.current < 0) {
        handleNext()
      } else {
        handlePrev()
      }
    }
    touchStartXRef.current = null
    touchDeltaXRef.current = 0
  }

  const handleLookup = (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    const num = parseInt(problemId.trim(), 10)
    if (isNaN(num) || num <= 0) {
      setError('Please enter a valid positive problem number.')
      return
    }
    navigate(`/problems/${num}`)
  }

  const handleSelectFeatured = (id: number) => {
    navigate(`/problems/${id}`)
  }

  const renderBenchmarkCard = (problem: FeaturedProblem, index: number) => {
    const isHoveredCard = hoveredCardId === problem.id

    return (
      <div
        key={problem.id}
        ref={index === 0 ? cardMeasureRef : undefined}
        role="button"
        tabIndex={0}
        onClick={() => handleSelectFeatured(problem.id)}
        onKeyDown={(e) => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault()
            handleSelectFeatured(problem.id)
          }
        }}
        onMouseEnter={() => setHoveredCardId(problem.id)}
        onMouseLeave={() => setHoveredCardId(null)}
        aria-label={`Open benchmark problem #${problem.id}: ${problem.title}, ${problem.difficulty} difficulty`}
        className={`group relative w-[85vw] max-w-[320px] sm:w-[calc(50%-8px)] lg:w-[calc((100%-32px)/3)] shrink-0 p-4 rounded-lg flex flex-col justify-between space-y-3 select-none cursor-pointer transition-all duration-200 ease-out border focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-action focus-visible:border-transparent ${
          isHoveredCard
            ? 'border-action bg-surface-hover shadow-lg shadow-black/40 -translate-y-0.5'
            : 'border-divider bg-surface hover:border-action hover:bg-surface-hover hover:shadow-lg hover:shadow-black/40 hover:-translate-y-0.5'
        }`}
      >
        <div className="flex items-start justify-between gap-2">
          <div className="flex items-center gap-2 min-w-0">
            <span className="text-xs font-mono font-semibold text-action shrink-0">
              #{problem.id}
            </span>
            <h3 className="text-sm font-medium text-text group-hover:text-action transition-colors truncate">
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

        <div className="flex items-center justify-between pt-2 border-t border-divider">
          <div className="flex flex-wrap gap-1">
            {problem.tags.slice(0, 2).map((tag) => (
              <span
                key={tag}
                className="text-[10px] px-2 py-0.5 rounded bg-canvas text-muted border border-divider"
              >
                {tag}
              </span>
            ))}
          </div>
          <ArrowRight className="w-3.5 h-3.5 text-subtle group-hover:text-action group-hover:translate-x-0.5 transition-all shrink-0" />
        </div>
      </div>
    )
  }

  // Calculate track transform offset
  const computedOffset =
    cardWidth > 0 ? currentIndex * (cardWidth + GAP_PIXELS) : 0

  return (
    <div className="max-w-5xl mx-auto space-y-8 py-4">
      {/* Primary Discovery Section */}
      <div className="p-4 sm:p-6 bg-surface border border-divider rounded-lg space-y-4">
        <div className="max-w-2xl space-y-2">
          <h1 className="text-xl sm:text-2xl font-semibold tracking-tight text-text">
            Find a problem to solve
          </h1>
          <p className="text-sm text-muted leading-relaxed">
            Enter a LeetCode problem number to fetch its specification, synthesize brute-force and optimized C++17 candidates, and observe compiler and execution harnesses.
          </p>
        </div>

        {/* Problem Number Lookup Form */}
        <form onSubmit={handleLookup} className="flex flex-col sm:flex-row gap-2.5 max-w-lg pt-1">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-subtle" />
            <input
              type="number"
              min="1"
              placeholder="Enter LeetCode problem # (e.g. 1)"
              value={problemId}
              onChange={(e) => {
                setProblemId(e.target.value)
                if (error) setError(null)
              }}
              aria-label="LeetCode problem number"
              className="w-full pl-9 pr-3 py-2 text-sm rounded bg-canvas border border-divider text-text placeholder-subtle font-mono focus-visible:outline-none focus-visible:border-action focus-visible:ring-1 focus-visible:ring-action transition-colors"
            />
          </div>
          <Button type="submit" variant="primary" size="md">
            Inspect problem
          </Button>
        </form>
        {error && (
          <p className="text-xs text-failure font-mono">{error}</p>
        )}
      </div>

      {/* Common Problems Benchmark Carousel */}
      <div className="space-y-3">
        <div className="flex items-center justify-between border-b border-divider pb-2 gap-2">
          <h2 className="text-sm font-semibold text-text">
            Common benchmark problems
          </h2>

          {/* Carousel Accessibility & Manual Navigation Controls */}
          <div className="flex items-center gap-1.5 shrink-0">
            <button
              type="button"
              onClick={handlePrev}
              disabled={isAtStart}
              aria-disabled={isAtStart}
              title={
                isAtStart
                  ? 'At start of benchmark problems'
                  : 'Previous benchmark problem'
              }
              aria-label="Previous benchmark problem"
              className={`p-1.5 rounded bg-surface border border-divider transition-colors focus-visible:ring-1 focus-visible:ring-action ${
                isAtStart
                  ? 'opacity-35 cursor-not-allowed text-subtle'
                  : 'text-muted hover:text-text hover:bg-surface-hover cursor-pointer'
              }`}
            >
              <ChevronLeft className="w-3.5 h-3.5" />
            </button>
            <button
              type="button"
              onClick={handleNext}
              disabled={isAtEnd}
              aria-disabled={isAtEnd}
              title={
                isAtEnd
                  ? 'At end of benchmark problems'
                  : 'Next benchmark problem'
              }
              aria-label="Next benchmark problem"
              className={`p-1.5 rounded bg-surface border border-divider transition-colors focus-visible:ring-1 focus-visible:ring-action ${
                isAtEnd
                  ? 'opacity-35 cursor-not-allowed text-subtle'
                  : 'text-muted hover:text-text hover:bg-surface-hover cursor-pointer'
              }`}
            >
              <ChevronRight className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>

        {/* Carousel Viewport with Fade Edges */}
        <div
          className="relative w-full overflow-hidden py-2"
          onMouseEnter={() => setIsHovered(true)}
          onMouseLeave={() => {
            setIsHovered(false)
            setHoveredCardId(null)
          }}
          onFocus={() => setIsFocused(true)}
          onBlur={(e) => {
            if (!e.currentTarget.contains(e.relatedTarget)) {
              setIsFocused(false)
            }
          }}
          onTouchStart={handleTouchStart}
          onTouchMove={handleTouchMove}
          onTouchEnd={handleTouchEnd}
        >
          {/* Subtle edge gradient masks */}
          <div
            className="pointer-events-none absolute left-0 top-0 bottom-0 w-4 sm:w-8 z-10 bg-gradient-to-r from-canvas to-transparent"
            aria-hidden="true"
          />
          <div
            className="pointer-events-none absolute right-0 top-0 bottom-0 w-4 sm:w-8 z-10 bg-gradient-to-l from-canvas to-transparent"
            aria-hidden="true"
          />

          <div
            ref={viewportRef}
            className="benchmark-carousel-viewport"
            tabIndex={-1}
            aria-label="Common benchmark problems carousel"
          >
            <div
              ref={trackRef}
              className="benchmark-carousel-track gap-4"
              style={{
                transform: `translateX(-${computedOffset}px)`,
                transition: reducedMotion
                  ? 'none'
                  : 'transform 600ms cubic-bezier(0.4, 0, 0.2, 1)',
              }}
            >
              {problems.map((problem, index) =>
                renderBenchmarkCard(problem, index)
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Engineering Workbench Compact Feature Strip */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-3 pt-1">
        <div className="p-3 bg-surface border border-divider rounded-lg space-y-1 hover:border-action/40 transition-colors">
          <div className="flex items-center gap-2 text-xs font-semibold text-text">
            <Code2 className="w-3.5 h-3.5 text-action shrink-0" />
            <span className="truncate">Dual candidate synthesis</span>
          </div>
          <p className="text-[11px] sm:text-xs text-muted leading-snug">
            Brute-force and optimized C++17 solutions.
          </p>
        </div>

        <div className="p-3 bg-surface border border-divider rounded-lg space-y-1 hover:border-success/40 transition-colors">
          <div className="flex items-center gap-2 text-xs font-semibold text-text">
            <ShieldCheck className="w-3.5 h-3.5 text-success shrink-0" />
            <span className="truncate">Differential test harness</span>
          </div>
          <p className="text-[11px] sm:text-xs text-muted leading-snug">
            Compile, execute, and compare test results.
          </p>
        </div>

        <div className="p-3 bg-surface border border-divider rounded-lg space-y-1 hover:border-attention/40 transition-colors">
          <div className="flex items-center gap-2 text-xs font-semibold text-text">
            <RefreshCw className="w-3.5 h-3.5 text-attention shrink-0" />
            <span className="truncate">Iterative self-repair</span>
          </div>
          <p className="text-[11px] sm:text-xs text-muted leading-snug">
            Diagnose failures and attempt bounded repairs.
          </p>
        </div>
      </div>
    </div>
  )
}
