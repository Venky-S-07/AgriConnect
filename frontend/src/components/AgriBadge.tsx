import React from 'react';

export interface AgriBadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  variant?: 'success' | 'warning' | 'error' | 'info' | 'purple' | 'neutral';
  size?: 'sm' | 'md';
  dot?: boolean;
}

export const AgriBadge: React.FC<AgriBadgeProps> = ({
  variant = 'neutral',
  size = 'md',
  dot = false,
  children,
  className = '',
  ...props
}) => {
  const baseClasses =
    'inline-flex items-center font-semibold rounded-full border transition-colors select-none tracking-tight';

  const sizeClasses = {
    sm: 'text-xs px-2 py-0.5 gap-1',
    md: 'text-xs sm:text-sm px-2.5 py-1 gap-1.5',
  };

  const variantClasses = {
    success: 'bg-emerald-100 text-emerald-900 border-emerald-300',
    warning: 'bg-amber-100 text-amber-950 border-amber-300 font-bold',
    error: 'bg-rose-100 text-rose-900 border-rose-300 font-bold',
    info: 'bg-sky-100 text-sky-950 border-sky-300',
    purple: 'bg-purple-100 text-purple-950 border-purple-300',
    neutral: 'bg-slate-100 text-slate-800 border-slate-300',
  };

  const dotColorClasses = {
    success: 'bg-emerald-600',
    warning: 'bg-amber-600',
    error: 'bg-rose-600',
    info: 'bg-sky-600',
    purple: 'bg-purple-600',
    neutral: 'bg-slate-500',
  };

  return (
    <span
      className={`${baseClasses} ${sizeClasses[size]} ${variantClasses[variant]} ${className}`}
      {...props}
    >
      {dot && (
        <span
          className={`w-1.5 h-1.5 rounded-full flex-shrink-0 ${dotColorClasses[variant]}`}
          aria-hidden="true"
        />
      )}
      <span>{children}</span>
    </span>
  );
};
