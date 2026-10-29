import React from 'react'

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'outline' | 'danger' | 'ghost'
  size?: 'sm' | 'md' | 'lg'
  isLoading?: boolean
  leftIcon?: React.ReactNode
  rightIcon?: React.ReactNode
}

export const Button: React.FC<ButtonProps> = ({
  children,
  variant = 'primary',
  size = 'md',
  isLoading = false,
  disabled = false,
  leftIcon,
  rightIcon,
  className = '',
  ...props
}) => {
  const sizeMap = {
    sm: 'px-2.5 py-1.5 text-xs min-h-[30px]',
    md: 'px-3.5 py-1.5 text-xs sm:text-sm min-h-[36px]',
    lg: 'px-4.5 py-2 text-sm sm:text-base min-h-[42px]',
  }

  const variantMap = {
    primary:
      'bg-action text-canvas font-semibold hover:bg-action-hover active:bg-action-active shadow-xs focus-visible:ring-2 focus-visible:ring-action focus-visible:ring-offset-2 focus-visible:ring-offset-canvas',
    secondary:
      'bg-surface text-text border border-divider hover:bg-surface-hover hover:border-action/50 active:bg-surface-card focus-visible:ring-2 focus-visible:ring-action focus-visible:ring-offset-2 focus-visible:ring-offset-canvas',
    outline:
      'bg-transparent text-action border border-divider hover:border-action hover:bg-action/10 active:bg-action/20 focus-visible:ring-2 focus-visible:ring-action focus-visible:ring-offset-2 focus-visible:ring-offset-canvas',
    danger:
      'bg-failure/12 text-failure border border-failure/35 hover:bg-failure/20 active:bg-failure/25 focus-visible:ring-2 focus-visible:ring-failure focus-visible:ring-offset-2 focus-visible:ring-offset-canvas',
    ghost:
      'bg-transparent text-muted hover:text-text hover:bg-surface active:bg-surface-card focus-visible:ring-2 focus-visible:ring-action',
  }

  const isDisabled = disabled || isLoading

  return (
    <button
      disabled={isDisabled}
      className={`inline-flex items-center justify-center gap-2 rounded-lg transition-all duration-150 select-none cursor-pointer disabled:cursor-not-allowed disabled:opacity-50 disabled:shadow-none ${sizeMap[size]} ${variantMap[variant]} ${className}`}
      {...props}
    >
      {isLoading ? (
        <svg
          className="animate-spin -ml-0.5 h-4 w-4 text-current"
          xmlns="http://www.w3.org/2000/svg"
          fill="none"
          viewBox="0 0 24 24"
        >
          <circle
            className="opacity-25"
            cx="12"
            cy="12"
            r="10"
            stroke="currentColor"
            strokeWidth="4"
          />
          <path
            className="opacity-75"
            fill="currentColor"
            d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
          />
        </svg>
      ) : (
        leftIcon
      )}
      <span>{children}</span>
      {!isLoading && rightIcon}
    </button>
  )
}
