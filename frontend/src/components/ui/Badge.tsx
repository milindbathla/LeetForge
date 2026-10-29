import React from 'react'

export interface BadgeProps {
  children: React.ReactNode
  variant?: 'default' | 'success' | 'warning' | 'error' | 'info' | 'accent' | 'attention' | 'easy' | 'medium' | 'hard'
  size?: 'sm' | 'md'
  className?: string
}

export const Badge: React.FC<BadgeProps> = ({
  children,
  variant = 'default',
  size = 'md',
  className = '',
}) => {
  const sizeClasses = size === 'sm' ? 'px-2 py-0.5 text-[11px]' : 'px-2.5 py-1 text-xs'

  const variantMap: Record<string, string> = {
    default: 'bg-surface text-muted border border-divider',
    info: 'bg-action/12 text-action border border-action/30',
    accent: 'bg-action/15 text-action border border-action/35',
    attention: 'bg-attention/14 text-attention border border-attention/35',
    success: 'bg-success/12 text-success border border-success/30',
    warning: 'bg-warning/12 text-warning border border-warning/30',
    error: 'bg-failure/12 text-failure border border-failure/30',
    easy: 'bg-success/12 text-success border border-success/30 font-medium',
    medium: 'bg-warning/12 text-warning border border-warning/30 font-medium',
    hard: 'bg-failure/12 text-failure border border-failure/30 font-medium',
  }

  const chosenVariant = variantMap[variant] || variantMap.default

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded font-mono font-medium tracking-tight transition-colors ${sizeClasses} ${chosenVariant} ${className}`}
    >
      {children}
    </span>
  )
}
