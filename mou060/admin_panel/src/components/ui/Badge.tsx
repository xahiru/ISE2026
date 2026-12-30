// ERBS Admin Dashboard - Badge Component
import { forwardRef, HTMLAttributes } from 'react';
import { clsx } from 'clsx';

export type BadgeVariant =
  | 'available'
  | 'rented'
  | 'maintenance'
  | 'retired'
  | 'pending'
  | 'paid'
  | 'failed'
  | 'cancelled'
  | 'active'
  | 'completed'
  | 'default';

export interface BadgeProps extends HTMLAttributes<HTMLSpanElement> {
  variant?: BadgeVariant;
  size?: 'sm' | 'md';
  dot?: boolean;
}

const variantStyles: Record<BadgeVariant, string> = {
  available: 'bg-[var(--color-success-light)] text-[var(--color-success)]',
  rented: 'bg-[var(--color-info-light)] text-[var(--color-info)]',
  maintenance: 'bg-[var(--color-warning-light)] text-[var(--color-warning)]',
  retired: 'bg-[var(--color-card-bg)] text-[var(--color-tertiary-text)]',
  pending: 'bg-[var(--color-warning-light)] text-[var(--color-warning)]',
  paid: 'bg-[var(--color-success-light)] text-[var(--color-success)]',
  failed: 'bg-[var(--color-error-light)] text-[var(--color-error)]',
  cancelled: 'bg-[var(--color-card-bg)] text-[var(--color-tertiary-text)]',
  active: 'bg-[var(--color-info-light)] text-[var(--color-info)]',
  completed: 'bg-[var(--color-success-light)] text-[var(--color-success)]',
  default: 'bg-[var(--color-card-bg)] text-[var(--color-secondary-text)]',
};

const sizeStyles = {
  sm: 'px-2 py-0.5 text-xs',
  md: 'px-2.5 py-1 text-xs',
};

export const Badge = forwardRef<HTMLSpanElement, BadgeProps>(
  ({ variant = 'default', size = 'md', dot = false, className = '', children, ...props }, ref) => {
    return (
      <span
        ref={ref}
        className={clsx(
          'inline-flex items-center gap-1.5 font-medium rounded-full',
          variantStyles[variant],
          sizeStyles[size],
          className
        )}
        {...props}
      >
        {dot && (
          <span
            className={clsx(
              'w-1.5 h-1.5 rounded-full',
              variant === 'available' && 'bg-[var(--color-success)]',
              variant === 'rented' && 'bg-[var(--color-info)]',
              variant === 'maintenance' && 'bg-[var(--color-warning)]',
              variant === 'retired' && 'bg-[var(--color-tertiary-text)]',
              variant === 'pending' && 'bg-[var(--color-warning)]',
              variant === 'paid' && 'bg-[var(--color-success)]',
              variant === 'failed' && 'bg-[var(--color-error)]',
              variant === 'cancelled' && 'bg-[var(--color-tertiary-text)]',
              variant === 'active' && 'bg-[var(--color-info)]',
              variant === 'completed' && 'bg-[var(--color-success)]',
              variant === 'default' && 'bg-[var(--color-tertiary-text)]'
            )}
          />
        )}
        {children}
      </span>
    );
  }
);

Badge.displayName = 'Badge';

// Helper function to get badge variant from status
export const getStatusBadgeVariant = (status: string): BadgeVariant => {
  const statusLower = status.toLowerCase();
  if (statusLower === 'available') return 'available';
  if (statusLower === 'rented') return 'rented';
  if (statusLower === 'maintenance') return 'maintenance';
  if (statusLower === 'retired') return 'retired';
  if (statusLower === 'pending') return 'pending';
  if (statusLower === 'paid') return 'paid';
  if (statusLower === 'failed') return 'failed';
  if (statusLower === 'cancelled') return 'cancelled';
  if (statusLower === 'active') return 'active';
  if (statusLower === 'completed') return 'completed';
  return 'default';
};