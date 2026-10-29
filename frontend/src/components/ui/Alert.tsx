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
      container: 'bg-action/8 border-action/30 text-text',
      icon: <Info className="w-4 h-4 text-action shrink-0 mt-0.5" />,
      titleColor: 'text-action',
    },
    warning: {
      container: 'bg-warning/8 border-warning/30 text-text',
      icon: <AlertTriangle className="w-4 h-4 text-warning shrink-0 mt-0.5" />,
      titleColor: 'text-warning',
    },
    error: {
      container: 'bg-failure/8 border-failure/30 text-text',
      icon: <AlertCircle className="w-4 h-4 text-failure shrink-0 mt-0.5" />,
      titleColor: 'text-failure',
    },
    success: {
      container: 'bg-success/8 border-success/30 text-text',
      icon: <CheckCircle className="w-4 h-4 text-success shrink-0 mt-0.5" />,
      titleColor: 'text-success',
    },
    security: {
      container: 'bg-attention/8 border-attention/35 text-text',
      icon: <ShieldAlert className="w-4 h-4 text-attention shrink-0 mt-0.5" />,
      titleColor: 'text-attention',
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
