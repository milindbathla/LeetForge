import React from 'react'

export interface BadgeProps {
  children: React.ReactNode
  variant?: 'default' | 'success' | 'warning' | 'error' | 'info' | 'accent' | 'easy' | 'medium' | 'hard'
  size?: 'sm' | 'md'
  className?: string
}

export const Badge: React.FC<BadgeProps> = ({
  children,
  variant = 'default',
  size = 'md',
  className = '',
}) => {
  const sizeClasses = size === 'sm' ? 'px-2 py-0.5 text-xs' : 'px-2.5 py-1 text-xs'

  const variantMap: Record<string, string> = {
    default: 'bg-[#17212B] text-[#94A3B8] border border-[#263341]',
    info: 'bg-sky-950/60 text-sky-400 border border-sky-800/60',
    accent: 'bg-sky-500/20 text-[#38BDF8] border border-sky-500/40',
    success: 'bg-emerald-950/60 text-emerald-400 border border-emerald-800/60',
    warning: 'bg-amber-950/60 text-amber-400 border border-amber-800/60',
    error: 'bg-rose-950/60 text-rose-400 border border-rose-800/60',
    easy: 'bg-emerald-950/60 text-emerald-400 border border-emerald-800/60 font-medium',
    medium: 'bg-amber-950/60 text-amber-400 border border-amber-800/60 font-medium',
    hard: 'bg-rose-950/60 text-rose-400 border border-rose-800/60 font-medium',
  }

  const chosenVariant = variantMap[variant] || variantMap.default

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full font-medium tracking-wide transition-colors ${sizeClasses} ${chosenVariant} ${className}`}
    >
      {children}
    </span>
  )
}
