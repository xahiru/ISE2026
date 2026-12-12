// ERBS Admin Dashboard - Form Field Components
import { forwardRef, TextareaHTMLAttributes } from 'react';
import { clsx } from 'clsx';

// Textarea
export interface TextareaProps extends TextareaHTMLAttributes<HTMLTextAreaElement> {
  label?: string;
  error?: string;
  helperText?: string;
  fullWidth?: boolean;
}

export const Textarea = forwardRef<HTMLTextAreaElement, TextareaProps>(
  (
    {
      label,
      error,
      helperText,
      fullWidth = true,
      className = '',
      id: providedId,
      disabled,
      required,
      ...props
    },
    ref
  ) => {
    const generatedId = `textarea-${Math.random().toString(36).substr(2, 9)}`;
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
      resize-y min-h-[100px]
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
        <textarea
          ref={ref}
          id={id}
          className={clsx(baseStyles, focusStyles, errorStyles)}
          disabled={disabled}
          required={required}
          aria-invalid={error ? 'true' : 'false'}
          aria-describedby={error ? errorId : helperText ? helperId : undefined}
          {...props}
        />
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

Textarea.displayName = 'Textarea';

// Checkbox
export interface CheckboxProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label: string;
  description?: string;
}

export const Checkbox = forwardRef<HTMLInputElement, CheckboxProps>(
  ({ label, description, className = '', id: providedId, ...props }, ref) => {
    const generatedId = `checkbox-${Math.random().toString(36).substr(2, 9)}`;
    const id = providedId || generatedId;

    return (
      <div className={clsx('flex items-start gap-3', className)}>
        <input
          ref={ref}
          type="checkbox"
          id={id}
          className={clsx(
            'mt-1 w-4 h-4 rounded border-[var(--color-border)]',
            'text-[var(--color-primary-pink)] focus:ring-2 focus:ring-[var(--color-primary-pink-light)]',
            'checked:bg-[var(--color-primary-pink)] checked:border-[var(--color-primary-pink)]',
            'disabled:opacity-50 disabled:cursor-not-allowed'
          )}
          {...props}
        />
        <label htmlFor={id} className="cursor-pointer flex flex-col">
          <span className="text-sm font-medium text-[var(--color-primary-text)]">{label}</span>
          {description && (
            <span className="text-xs text-[var(--color-secondary-text)]">{description}</span>
          )}
        </label>
      </div>
    );
  }
);

Checkbox.displayName = 'Checkbox';

// Radio Group
export interface RadioOption {
  value: string;
  label: string;
  description?: string;
  disabled?: boolean;
}

export interface RadioGroupProps {
  name: string;
  value: string;
  onChange: (value: string) => void;
  options: RadioOption[];
  label?: string;
  error?: string;
  orientation?: 'horizontal' | 'vertical';
  className?: string;
}

export const RadioGroup = ({
  name,
  value,
  onChange,
  options,
  label,
  error,
  orientation = 'vertical',
  className = '',
}: RadioGroupProps) => {
  const errorId = `${name}-error`;

  return (
    <div className={clsx('flex flex-col gap-2', className)}>
      {label && (
        <label className="text-sm font-medium text-[var(--color-primary-text)]">{label}</label>
      )}
      <div
        className={clsx(
          'flex gap-4',
          orientation === 'horizontal' ? 'flex-wrap' : 'flex-col'
        )}
        role="radiogroup"
        aria-label={label}
        aria-describedby={error ? errorId : undefined}
      >
        {options.map((option) => (
          <label
            key={option.value}
            className={clsx(
              'flex items-center gap-2 cursor-pointer',
              option.disabled && 'opacity-50 cursor-not-allowed'
            )}
          >
            <input
              type="radio"
              name={name}
              value={option.value}
              checked={value === option.value}
              onChange={() => !option.disabled && onChange(option.value)}
              disabled={option.disabled}
              className={clsx(
                'w-4 h-4 border-[var(--color-border)]',
                'text-[var(--color-primary-pink)] focus:ring-2 focus:ring-[var(--color-primary-pink-light)]',
                'checked:border-[var(--color-primary-pink)]'
              )}
            />
            <div>
              <span className="text-sm font-medium text-[var(--color-primary-text)]">{option.label}</span>
              {option.description && (
                <p className="text-xs text-[var(--color-secondary-text)]">{option.description}</p>
              )}
            </div>
          </label>
        ))}
      </div>
      {error && <p id={errorId} className="text-xs text-[var(--color-error)]" role="alert">{error}</p>}
    </div>
  );
};