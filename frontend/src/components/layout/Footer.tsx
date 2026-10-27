import React from 'react'
import { ShieldCheck, Info } from 'lucide-react'

export const Footer: React.FC = () => {
  return (
    <footer className="mt-auto border-t border-[#263341] bg-[#0B0F14] py-6 px-4 text-xs text-[#94A3B8]">
      <div className="max-w-7xl mx-auto flex flex-col md:flex-row items-center justify-between gap-4">
        <div className="flex items-center gap-2">
          <ShieldCheck className="w-4 h-4 text-[#38BDF8]" />
          <span>
            <strong className="text-[#E5E7EB]">LeetForge</strong> — Agentic AI Algorithmic Problem Solving System
          </span>
        </div>

        <div className="flex items-center gap-2 text-center md:text-right max-w-xl">
          <Info className="w-3.5 h-3.5 text-amber-400 shrink-0 hidden sm:inline" />
          <p className="text-[11px] leading-relaxed">
            <strong className="text-[#E5E7EB]">Integrity Notice:</strong> Passing official examples is not proof of complete algorithmic correctness. Edge cases, large constraints, and unseen inputs require formal verification.
          </p>
        </div>
      </div>
    </footer>
  )
}
