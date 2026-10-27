import React from 'react'
import { AlertCircle, AlertTriangle, CheckCircle, Info, ShieldAlert } from 'lucide-react'

export interface AlertProps {
  children: React.ReactNode
  title?: string
  variant?: 'info' | 'warning' | 'error' | 'success' | 'security'
  className?: string
  action?: React.ReactNode
}

export const Alert: React.FC<AlertProps> = ({
  children,
  title,
  variant = 'info',
  className = '',
  action,
}) => {
  const variantStyles = {
    info: {
      container: 'bg-sky-950/40 border-sky-800/60 text-sky-200',
      icon: <Info className="w-5 h-5 text-[#38BDF8] shrink-0 mt-0.5" />,
      titleColor: 'text-[#38BDF8]',
    },
    warning: {
      container: 'bg-amber-950/40 border-amber-800/60 text-amber-200',
      icon: <AlertTriangle className="w-5 h-5 text-amber-400 shrink-0 mt-0.5" />,
      titleColor: 'text-amber-400',
    },
    error: {
      container: 'bg-rose-950/40 border-rose-800/60 text-rose-200',
      icon: <AlertCircle className="w-5 h-5 text-rose-400 shrink-0 mt-0.5" />,
      titleColor: 'text-rose-400',
    },
    success: {
      container: 'bg-emerald-950/40 border-emerald-800/60 text-emerald-200',
      icon: <CheckCircle className="w-5 h-5 text-emerald-400 shrink-0 mt-0.5" />,
      titleColor: 'text-emerald-400',
    },
    security: {
      container: 'bg-indigo-950/40 border-indigo-800/60 text-indigo-200',
      icon: <ShieldAlert className="w-5 h-5 text-indigo-400 shrink-0 mt-0.5" />,
      titleColor: 'text-indigo-400',
    },
  }

  const current = variantStyles[variant]

  return (
    <div
      role="alert"
      className={`flex items-start gap-3 p-3.5 border rounded-lg text-sm ${current.container} ${className}`}
    >
      {current.icon}
      <div className="flex-1 min-w-0">
        {title && (
          <h4 className={`font-semibold mb-1 leading-snug ${current.titleColor}`}>
            {title}
          </h4>
        )}
        <div className="text-xs leading-relaxed opacity-90">{children}</div>
      </div>
      {action && <div className="shrink-0">{action}</div>}
    </div>
  )
}
