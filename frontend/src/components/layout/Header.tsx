import React, { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Search } from 'lucide-react'
import { useQuery } from '@tanstack/react-query'
import { fetchBackendHealth } from '../../api/problems'

export const Header: React.FC = () => {
  const [searchId, setSearchId] = useState('')
  const navigate = useNavigate()

  const { data: health, isSuccess, isError } = useQuery({
    queryKey: ['backendHealth'],
    queryFn: fetchBackendHealth,
    refetchInterval: 30000,
    retry: 1,
  })

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault()
    const trimmed = searchId.trim()
    const num = parseInt(trimmed, 10)
    if (!isNaN(num) && num > 0) {
      navigate(`/problems/${num}`)
      setSearchId('')
    }
  }

  return (
    <header className="sticky top-0 z-40 bg-canvas/95 backdrop-blur-sm border-b border-divider">
      <div className="max-w-7xl mx-auto px-3 sm:px-6 lg:px-8 h-13 flex items-center justify-between gap-2 sm:gap-4">
        {/* Brand */}
        <div className="flex items-center gap-3 sm:gap-6 min-w-0">
          <Link
            to="/"
            className="flex items-center gap-3 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-action rounded py-0.5 group shrink-0"
            aria-label="LeetForge Home"
          >
            <img
              src="/branding/leetforge-logo.png"
              alt="LeetForge"
              className="h-6.5 sm:h-8 w-auto object-contain transition-opacity group-hover:opacity-90"
            />
            <span className="hidden lg:inline-block text-[11px] text-subtle font-mono tracking-normal border-l border-divider pl-2.5 select-none">
              Algorithm Workbench
            </span>
          </Link>

          <nav className="hidden md:flex items-center gap-1 text-xs font-medium">
            <Link
              to="/"
              className="px-2.5 py-1.5 rounded text-muted hover:text-text hover:bg-surface transition-colors"
            >
              Problem Discovery
            </Link>
          </nav>
        </div>

        {/* Quick Problem ID Search & API Health */}
        <div className="flex items-center gap-1.5 sm:gap-3 shrink-0">
          <form onSubmit={handleSearch} className="relative flex items-center">
            <div className="relative">
              <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-subtle" />
              <input
                type="number"
                min="1"
                placeholder="Problem #"
                value={searchId}
                onChange={(e) => setSearchId(e.target.value)}
                aria-label="Lookup problem by number"
                className="w-24 sm:w-36 md:w-40 pl-7 sm:pl-8 pr-2 sm:pr-2.5 py-1 text-xs rounded bg-surface border border-divider text-text placeholder-subtle focus-visible:outline-none focus-visible:border-action focus-visible:ring-1 focus-visible:ring-action font-mono transition-colors"
              />
            </div>
            <button
              type="submit"
              className="ml-1 sm:ml-1.5 px-2 sm:px-2.5 py-1 text-xs font-medium rounded bg-surface border border-divider text-text hover:border-action hover:text-action transition-colors cursor-pointer"
            >
              Go
            </button>
          </form>

          {/* Service Health Indicator */}
          <div
            role="status"
            aria-label={
              isSuccess
                ? `Backend online (v${health?.version || '1.0'})`
                : isError
                ? 'Backend offline (Connection failed)'
                : 'Connecting to backend...'
            }
            title={
              isSuccess
                ? `Backend online (v${health?.version || '1.0'})`
                : isError
                ? 'Backend offline (Connection failed)'
                : 'Connecting to backend...'
            }
            className="flex items-center gap-1.5 px-2 py-1 rounded bg-surface border border-divider text-[11px] text-muted select-none"
          >
            <span
              className={`w-2 h-2 rounded-full ${
                isSuccess
                  ? 'bg-success'
                  : isError
                  ? 'bg-failure'
                  : 'bg-warning'
              }`}
              aria-hidden="true"
            />
            <span className="sr-only">
              {isSuccess ? 'Backend API online' : isError ? 'Backend API offline' : 'Connecting to backend'}
            </span>
            <span className="hidden sm:inline font-mono text-[10px]" aria-hidden="true">
              {isSuccess ? 'API online' : isError ? 'Offline' : 'Connecting'}
            </span>
          </div>
        </div>
      </div>
    </header>
  )
}

