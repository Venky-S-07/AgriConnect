import React from 'react';

export interface AgriCardProps extends React.HTMLAttributes<HTMLDivElement> {
  variant?: 'default' | 'elevated' | 'bordered' | 'accent' | 'warning' | 'danger';
  padding?: 'none' | 'sm' | 'md' | 'lg';
  interactive?: boolean;
}

export const AgriCard: React.FC<AgriCardProps> = ({
  variant = 'default',
  padding = 'md',
  interactive = false,
  children,
  className = '',
  ...props
}) => {
  const baseClasses = 'rounded-2xl transition-all duration-150 overflow-hidden';

  const paddingClasses = {
    none: 'p-0',
    sm: 'p-3 sm:p-4',
    md: 'p-4 sm:p-6',
    lg: 'p-6 sm:p-8',
  };

  const variantClasses = {
    default: 'bg-white border border-slate-200/90 shadow-sm',
    elevated: 'bg-white border border-slate-200 shadow-md hover:shadow-lg',
    bordered: 'bg-slate-50/60 border border-slate-300',
    accent: 'bg-agri-50/70 border border-agri-200 text-agri-950',
    warning: 'bg-amber-50/90 border border-amber-300 text-amber-950',
    danger: 'bg-rose-50/90 border border-rose-300 text-rose-950',
  };

  const interactiveClasses = interactive
    ? 'cursor-pointer hover:border-agri-400 hover:shadow-md active:scale-[0.99]'
    : '';

  return (
    <div
      className={`${baseClasses} ${paddingClasses[padding]} ${variantClasses[variant]} ${interactiveClasses} ${className}`}
      {...props}
    >
      {children}
    </div>
  );
};
