import React, { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Terminal, Search, Cpu, Activity } from 'lucide-react'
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
    <header className="sticky top-0 z-40 bg-[#0B0F14]/90 backdrop-blur-md border-b border-[#263341]">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-14 flex items-center justify-between gap-4">
        {/* Brand */}
        <div className="flex items-center gap-6">
          <Link
            to="/"
            className="flex items-center gap-2.5 text-[#E5E7EB] hover:text-[#38BDF8] transition-colors focus:outline-none"
          >
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-[#38BDF8] to-sky-700 flex items-center justify-center shadow-sm">
              <Terminal className="w-4 h-4 text-[#0B0F14] stroke-[2.5]" />
            </div>
            <div className="flex flex-col">
              <span className="font-bold tracking-tight text-base leading-none">
                Leet<span className="text-[#38BDF8]">Forge</span>
              </span>
              <span className="text-[10px] text-[#94A3B8] font-mono tracking-wider uppercase mt-0.5">
                AI Agentic Solver
              </span>
            </div>
          </Link>

          <nav className="hidden md:flex items-center gap-1 text-sm font-medium">
            <Link
              to="/"
              className="px-3 py-1.5 rounded-md text-[#94A3B8] hover:text-[#E5E7EB] hover:bg-[#17212B] transition-colors"
            >
              Problem Discovery
            </Link>
          </nav>
        </div>

        {/* Quick Problem ID Search Form */}
        <div className="flex items-center gap-3">
          <form onSubmit={handleSearch} className="relative flex items-center">
            <div className="relative">
              <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-[#94A3B8]" />
              <input
                type="number"
                min="1"
                placeholder="Problem ID (e.g. 1)"
                value={searchId}
                onChange={(e) => setSearchId(e.target.value)}
                className="w-36 sm:w-44 pl-8 pr-2.5 py-1 text-xs rounded-md bg-[#17212B] border border-[#263341] text-[#E5E7EB] placeholder-[#94A3B8] focus:outline-none focus:border-[#38BDF8] focus:ring-1 focus:ring-[#38BDF8] transition-all"
              />
            </div>
            <button
              type="submit"
              className="ml-1.5 px-2.5 py-1 text-xs font-medium rounded-md bg-[#263341] text-[#E5E7EB] hover:bg-[#38BDF8] hover:text-[#0B0F14] transition-colors cursor-pointer"
            >
              Go
            </button>
          </form>

          {/* Service Health Indicator */}
          <div
            title={
              isSuccess
                ? `Backend Online (${health.version})`
                : isError
                ? 'Backend Offline (Connection Failed)'
                : 'Connecting to Backend...'
            }
            className="flex items-center gap-1.5 px-2 py-1 rounded-md bg-[#111821] border border-[#263341] text-[11px] text-[#94A3B8]"
          >
            <span
              className={`w-2 h-2 rounded-full ${
                isSuccess
                  ? 'bg-emerald-400 shadow-[0_0_8px_rgba(52,211,153,0.6)] animate-pulse'
                  : isError
                  ? 'bg-rose-500 shadow-[0_0_8px_rgba(244,63,94,0.6)]'
                  : 'bg-amber-400'
              }`}
            />
            <span className="hidden sm:inline font-mono">
              {isSuccess ? 'API Live' : isError ? 'Offline' : 'Checking'}
            </span>
          </div>
        </div>
      </div>
    </header>
  )
}
