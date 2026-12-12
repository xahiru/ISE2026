// ERBS Admin Dashboard - Input Component
import { forwardRef, InputHTMLAttributes, useId } from 'react';
import { clsx } from 'clsx';

export interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
  helperText?: string;
  leftIcon?: React.ReactNode;
  rightIcon?: React.ReactNode;
  fullWidth?: boolean;
}

export const Input = forwardRef<HTMLInputElement, InputProps>(
  (
    {
      label,
      error,
      helperText,
      leftIcon,
      rightIcon,
      fullWidth = true,
      className = '',
      id: providedId,
      disabled,
      required,
      ...props
    },
    ref
  ) => {
    const generatedId = useId();
    const id = providedId || generatedId;
    const errorId = `${id}-error`;
    const helperId = `${id}-helper`;

    const baseStyles = `
      w-full
      font-sans text-sm
      text-[var(--color-primary-text)]
      bg-[var(--color-white)]
      border rounded-md
      px-4 py-2
      transition-all duration-150 ease
      outline-none
      placeholder:text-[var(--color-tertiary-text)]
      disabled:bg-[var(--color-card-bg)] disabled:text-[var(--color-disabled-text)] disabled:cursor-not-allowed
    `;

    const focusStyles = `
      focus:border-[var(--color-primary-pink)] focus:ring-3 focus:ring-[var(--color-primary-pink-light)]
    `;

    const errorStyles = error
      ? `border-[var(--color-error)] focus:border-[var(--color-error)] focus:ring-[var(--color-error-light)]`
      : `border-[var(--color-border)]`;

    const widthStyles = fullWidth ? 'w-full' : '';

    return (
      <div className={clsx('flex flex-col gap-1.5', widthStyles, className)}>
        {label && (
          <label
            htmlFor={id}
            className="text-sm font-medium text-[var(--color-primary-text)]"
          >
            {label}
            {required && <span className="text-[var(--color-error)] ml-1" aria-hidden="true">*</span>}
          </label>
        )}
        <div className="relative">
          {leftIcon && (
            <div className="absolute inset-y-0 left-0 flex items-center pl-3 pointer-events-none text-[var(--color-tertiary-text)]">
              {leftIcon}
            </div>
          )}
          <input
            ref={ref}
            id={id}
            className={clsx(
              baseStyles,
              focusStyles,
              errorStyles,
              leftIcon ? 'pl-10' : '',
              rightIcon ? 'pr-10' : ''
            )}
            disabled={disabled}
            required={required}
            aria-invalid={error ? 'true' : 'false'}
            aria-describedby={error ? errorId : helperText ? helperId : undefined}
            {...props}
          />
          {rightIcon && (
            <div className="absolute inset-y-0 right-0 flex items-center pr-3 pointer-events-none text-[var(--color-tertiary-text)]">
              {rightIcon}
            </div>
          )}
        </div>
        {error && (
          <p id={errorId} className="text-xs text-[var(--color-error)]" role="alert">
            {error}
          </p>
        )}
        {helperText && !error && (
          <p id={helperId} className="text-xs text-[var(--color-secondary-text)]">
            {helperText}
          </p>
        )}
      </div>
    );
  }
);

Input.displayName = 'Input';