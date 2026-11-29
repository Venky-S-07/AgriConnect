import React from 'react';
import { Loader2 } from 'lucide-react';

export interface AgriButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'outline' | 'danger' | 'ghost';
  size?: 'sm' | 'md' | 'lg';
  loading?: boolean;
  icon?: React.ReactNode;
  iconPosition?: 'left' | 'right';
}

export const AgriButton: React.FC<AgriButtonProps> = ({
  variant = 'primary',
  size = 'md',
  loading = false,
  icon,
  iconPosition = 'left',
  children,
  className = '',
  disabled,
  ...props
}) => {
  // Base classes with touch-first tap sizing and accessible focus ring
  const baseClasses =
    'inline-flex items-center justify-center font-semibold rounded-xl transition-all duration-150 select-none focus-visible:ring-2 focus-visible:ring-agri-600 focus-visible:ring-offset-2 focus:outline-none active:scale-[0.98] disabled:opacity-50 disabled:cursor-not-allowed disabled:active:scale-100';

  // Size variations: mobile-friendly touch targets
  const sizeClasses = {
    sm: 'text-xs px-3 py-1.5 min-h-[36px] gap-1.5',
    md: 'text-sm px-4 py-2.5 min-h-[44px] sm:min-h-[48px] gap-2',
    lg: 'text-base px-5 py-3 min-h-[52px] gap-2.5',
  };

  // High contrast color variations
  const variantClasses = {
    primary:
      'bg-agri-700 hover:bg-agri-800 text-white shadow-sm border border-agri-800 active:bg-agri-900',
    secondary:
      'bg-agri-100 hover:bg-agri-200 text-agri-900 border border-agri-300 active:bg-agri-300',
    outline:
      'bg-white hover:bg-slate-50 text-slate-800 border border-slate-300 shadow-sm active:bg-slate-100',
    danger:
      'bg-rose-700 hover:bg-rose-800 text-white border border-rose-800 shadow-sm active:bg-rose-900',
    ghost:
      'bg-transparent hover:bg-slate-100 text-slate-700 active:bg-slate-200',
  };

  const isDisabled = disabled || loading;

  return (
    <button
      className={`${baseClasses} ${sizeClasses[size]} ${variantClasses[variant]} ${className}`}
      disabled={isDisabled}
      {...props}
    >
      {loading ? (
        <Loader2 className="w-4 h-4 animate-spin text-current" />
      ) : icon && iconPosition === 'left' ? (
        <span className="flex-shrink-0">{icon}</span>
      ) : null}

      <span>{children}</span>

      {!loading && icon && iconPosition === 'right' ? (
        <span className="flex-shrink-0">{icon}</span>
      ) : null}
    </button>
  );
};
