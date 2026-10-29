import React from 'react'
import { ShieldAlert } from 'lucide-react'

export const Footer: React.FC = () => {
  return (
    <footer className="mt-auto border-t border-divider bg-canvas py-5 px-4 text-xs text-muted">
      <div className="max-w-7xl mx-auto flex flex-col md:flex-row items-center justify-between gap-4">
        <div className="flex items-center gap-2">
          <img
            src="/branding/leetforge-icon.png"
            alt="LeetForge"
            className="w-4 h-4 object-contain"
          />
          <span>
            <strong className="text-text font-semibold">LeetForge</strong> — Algorithm Workbench & Code Evaluation Environment
          </span>
        </div>

        <div className="flex items-center gap-2 text-center md:text-right max-w-xl">
          <ShieldAlert className="w-3.5 h-3.5 text-warning shrink-0 hidden sm:inline" />
          <p className="text-[11px] leading-relaxed text-subtle">
            <strong className="text-text font-medium">Integrity notice:</strong> Passing official examples is not proof of complete algorithmic correctness. Extreme edge cases and unseen inputs require formal verification.
          </p>
        </div>
      </div>
    </footer>
  )
}

