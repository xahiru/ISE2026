// ERBS Admin Dashboard - Select Component
import { forwardRef, SelectHTMLAttributes, useId } from 'react';
import { clsx } from 'clsx';

export interface SelectOption {
  value: string;
  label: string;
  disabled?: boolean;
}

export interface SelectProps extends SelectHTMLAttributes<HTMLSelectElement> {
  label?: string;
  error?: string;
  helperText?: string;
  options: SelectOption[];
  placeholder?: string;
  fullWidth?: boolean;
}

export const Select = forwardRef<HTMLSelectElement, SelectProps>(
  (
    {
      label,
      error,
      helperText,
      options,
      placeholder,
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
      appearance-none
      bg-[url("data:image/svg+xml,%3csvg xmlns='http://www.w3.org/2000/svg' fill='none' viewBox='0 0 20 20'%3e%3cpath stroke='%236b7280' stroke-linecap='round' stroke-linejoin='round' stroke-width='1.5' d='M6 8l4 4 4-4'/%3e%3c/svg%3e")] bg-[right_0.5rem_center] bg-no-repeat pr-10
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
        <select
          ref={ref}
          id={id}
          className={clsx(baseStyles, focusStyles, errorStyles)}
          disabled={disabled}
          required={required}
          aria-invalid={error ? 'true' : 'false'}
          aria-describedby={error ? errorId : helperText ? helperId : undefined}
          {...props}
        >
          {placeholder && (
            <option value="" disabled>
              {placeholder}
            </option>
          )}
          {options.map((option) => (
            <option key={option.value} value={option.value} disabled={option.disabled}>
              {option.label}
            </option>
          ))}
        </select>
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

Select.displayName = 'Select';