import React from 'react'

export interface CardProps {
  children: React.ReactNode
  className?: string
  title?: string
  subtitle?: string
  headerAction?: React.ReactNode
  noPadding?: boolean
}

export const Card: React.FC<CardProps> = ({
  children,
  className = '',
  title,
  subtitle,
  headerAction,
  noPadding = false,
}) => {
  return (
    <div
      className={`bg-[#111821] border border-[#263341] rounded-xl overflow-hidden shadow-sm transition-all duration-150 ${className}`}
    >
      {(title || headerAction) && (
        <div className="flex items-center justify-between px-4 py-3 border-b border-[#263341] bg-[#17212B]/40">
          <div>
            {title && (
              <h3 className="text-sm font-semibold text-[#E5E7EB] tracking-tight">
                {title}
              </h3>
            )}
            {subtitle && (
              <p className="text-xs text-[#94A3B8] mt-0.5">{subtitle}</p>
            )}
          </div>
          {headerAction && <div>{headerAction}</div>}
        </div>
      )}
      <div className={noPadding ? '' : 'p-4'}>{children}</div>
    </div>
  )
}
