// ERBS Admin Dashboard - Button Component
import { forwardRef, ButtonHTMLAttributes } from 'react';
import { clsx } from 'clsx';

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'outline' | 'ghost' | 'danger';
  size?: 'sm' | 'md' | 'lg';
  isLoading?: boolean;
  leftIcon?: React.ReactNode;
  rightIcon?: React.ReactNode;
  fullWidth?: boolean;
}

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  (
    {
      variant = 'primary',
      size = 'md',
      isLoading = false,
      leftIcon,
      rightIcon,
      fullWidth = false,
      className = '',
      disabled,
      children,
      ...props
    },
    ref
  ) => {
    const baseStyles = `
      inline-flex items-center justify-center gap-2
      font-sans font-medium
      rounded-md
      transition-all duration-150 ease
      cursor-pointer
      border-none
      outline-none
      focus-visible:ring-2 focus-visible:ring-offset-2
      disabled:opacity-50 disabled:cursor-not-allowed
    `;

    const variantStyles = {
      primary: `
        bg-[var(--color-primary-pink)] text-[var(--color-inverse-text)]
        hover:bg-[var(--color-primary-pink-hover)]
        focus-visible:ring-[var(--color-primary-pink)]
      `,
      secondary: `
        bg-[var(--color-primary-purple)] text-[var(--color-inverse-text)]
        hover:bg-[var(--color-primary-purple-hover)]
        focus-visible:ring-[var(--color-primary-purple)]
      `,
      outline: `
        bg-transparent text-[var(--color-primary-pink)] border border-[var(--color-primary-pink)]
        hover:bg-[var(--color-primary-pink-light)]
        focus-visible:ring-[var(--color-primary-pink)]
      `,
      ghost: `
        bg-transparent text-[var(--color-primary-text)]
        hover:bg-[var(--color-card-bg)]
        focus-visible:ring-[var(--color-primary-text)]
      `,
      danger: `
        bg-[var(--color-coral-red)] text-[var(--color-inverse-text)]
        hover:bg-[var(--color-coral-red-hover)]
        focus-visible:ring-[var(--color-coral-red)]
      `,
    };

    const sizeStyles = {
      sm: 'px-3 py-1.5 text-xs',
      md: 'px-4 py-2 text-sm',
      lg: 'px-6 py-3 text-base',
    };

    const widthStyles = fullWidth ? 'w-full' : '';

    return (
      <button
        ref={ref}
        className={clsx(baseStyles, variantStyles[variant], sizeStyles[size], widthStyles, className)}
        disabled={disabled || isLoading}
        {...props}
      >
        {isLoading ? (
          <svg
            className="animate-spin h-4 w-4"
            xmlns="http://www.w3.org/2000/svg"
            fill="none"
            viewBox="0 0 24 24"
            aria-hidden="true"
          >
            <circle
              className="opacity-25"
              cx="12"
              cy="12"
              r="10"
              stroke="currentColor"
              strokeWidth="3"
            />
            <path
              className="opacity-75"
              fill="currentColor"
              d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
            />
          </svg>
        ) : (
          <>
            {leftIcon && <span className="flex-shrink-0">{leftIcon}</span>}
            {children}
            {rightIcon && <span className="flex-shrink-0">{rightIcon}</span>}
          </>
        )}
      </button>
    );
  }
);

Button.displayName = 'Button';