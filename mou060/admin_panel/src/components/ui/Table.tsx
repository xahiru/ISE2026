// ERBS Admin Dashboard - Table Component
import { HTMLAttributes, ReactNode } from 'react';
import { clsx } from 'clsx';
import { ChevronUp, ChevronDown } from 'lucide-react';

export interface Column<T> {
  key: string;
  header: string;
  accessor: (row: T) => ReactNode;
  sortable?: boolean;
  width?: string;
  align?: 'left' | 'center' | 'right';
  className?: string;
}

export interface TableProps<T> extends HTMLAttributes<HTMLTableElement> {
  columns: Column<T>[];
  data: T[];
  keyExtractor: (row: T) => string;
  isLoading?: boolean;
  emptyMessage?: string;
  onRowClick?: (row: T) => void;
  sortBy?: string;
  sortOrder?: 'asc' | 'desc';
  onSort?: (key: string) => void;
  className?: string;
}

export function Table<T>({
  columns,
  data,
  keyExtractor,
  isLoading = false,
  emptyMessage = 'No data available',
  onRowClick,
  sortBy,
  sortOrder,
  onSort,
  className = '',
  ...props
}: TableProps<T>) {
  if (isLoading) {
    return (
      <div className="overflow-x-auto rounded-xl border border-[var(--color-border)]">
        <table className="w-full" {...props}>
          <thead>
            <tr>
              {columns.map((column) => (
                <th
                  key={column.key}
                  className={clsx(
                    'px-6 py-3 text-left',
                    'text-xs font-semibold text-[var(--color-secondary-text)]',
                    'bg-[var(--color-card-bg)] border-b border-[var(--color-border)]',
                    column.align === 'center' && 'text-center',
                    column.align === 'right' && 'text-right',
                    column.className
                  )}
                  style={{ width: column.width }}
                >
                  {column.header}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {Array.from({ length: 5 }).map((_, i) => (
              <tr key={i} className="animate-pulse">
                {columns.map((column) => (
                  <td key={column.key} className="px-6 py-4 whitespace-nowrap">
                    <div className="h-4 bg-[var(--color-border-light)] rounded w-3/4" />
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    );
  }

  if (data.length === 0) {
    return (
      <div className="rounded-xl border border-[var(--color-border)] p-12 text-center">
        <p className="text-[var(--color-secondary-text)]">{emptyMessage}</p>
      </div>
    );
  }

  return (
    <div className="overflow-x-auto rounded-xl border border-[var(--color-border)]">
      <table className={clsx('w-full', className)} {...props}>
        <thead>
          <tr>
            {columns.map((column) => (
              <th
                key={column.key}
                className={clsx(
                  'px-6 py-3 text-left',
                  'text-xs font-semibold text-[var(--color-secondary-text)] uppercase tracking-wider',
                  'bg-[var(--color-card-bg)] border-b border-[var(--color-border)]',
                  column.align === 'center' && 'text-center',
                  column.align === 'right' && 'text-right',
                  column.sortable && 'cursor-pointer select-none hover:bg-[var(--color-border-light)]',
                  column.className
                )}
                style={{ width: column.width }}
                onClick={column.sortable && onSort ? () => onSort(column.key) : undefined}
              >
                <div className="flex items-center gap-1">
                  {column.header}
                  {column.sortable && sortBy === column.key && (
                    <span className="flex flex-col -space-y-1">
                      {sortOrder === 'asc' ? (
                        <ChevronUp className="w-3 h-3 text-[var(--color-primary-pink)]" />
                      ) : (
                        <ChevronDown className="w-3 h-3 text-[var(--color-primary-pink)]" />
                      )}
                    </span>
                  )}
                </div>
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-[var(--color-border-light)]">
          {data.map((row) => (
            <tr
              key={keyExtractor(row)}
              className={clsx(
                'transition-colors',
                onRowClick && 'cursor-pointer hover:bg-[var(--color-page-bg)]'
              )}
              onClick={() => onRowClick?.(row)}
            >
              {columns.map((column) => (
                <td
                  key={column.key}
                  className={clsx(
                    'px-6 py-4 whitespace-nowrap text-sm text-[var(--color-primary-text)]',
                    column.align === 'center' && 'text-center',
                    column.align === 'right' && 'text-right',
                    column.className
                  )}
                >
                  {column.accessor(row)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

// Pagination Component
export interface PaginationProps {
  currentPage: number;
  totalPages: number;
  total: number;
  limit: number;
  onPageChange: (page: number) => void;
  onLimitChange?: (limit: number) => void;
  limitOptions?: number[];
  className?: string;
}

export const Pagination = ({
  currentPage,
  totalPages,
  total,
  limit,
  onPageChange,
  onLimitChange,
  limitOptions = [10, 20, 50, 100],
  className = '',
}: PaginationProps) => {
  if (totalPages <= 1 && !onLimitChange) return null;

  const start = (currentPage - 1) * limit + 1;
  const end = Math.min(currentPage * limit, total);

  return (
    <div className={clsx('flex flex-col sm:flex-row items-center justify-between gap-4 p-4 border-t border-[var(--color-border)]', className)}>
      <div className="text-sm text-[var(--color-secondary-text)]">
        Showing <span className="font-medium text-[var(--color-primary-text)]">{start}</span> to{' '}
        <span className="font-medium text-[var(--color-primary-text)]">{end}</span> of{' '}
        <span className="font-medium text-[var(--color-primary-text)]">{total}</span> results
      </div>

      <div className="flex items-center gap-3">
        {onLimitChange && (
          <select
            value={limit}
            onChange={(e) => onLimitChange(Number(e.target.value))}
            className="px-3 py-1.5 text-sm border border-[var(--color-border)] rounded-md bg-[var(--color-white)] focus:border-[var(--color-primary-pink)] focus:ring-2 focus:ring-[var(--color-primary-pink-light)]"
          >
            {limitOptions.map((option) => (
              <option key={option} value={option}>
                {option} per page
              </option>
            ))}
          </select>
        )}

        <div className="flex items-center gap-1">
          <button
            onClick={() => onPageChange(1)}
            disabled={currentPage === 1}
            className="p-1.5 rounded-md text-[var(--color-secondary-text)] hover:text-[var(--color-primary-text)] hover:bg-[var(--color-card-bg)] disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            aria-label="First page"
          >
            <ChevronUp className="w-4 h-4 rotate-90" />
          </button>
          <button
            onClick={() => onPageChange(currentPage - 1)}
            disabled={currentPage === 1}
            className="p-1.5 rounded-md text-[var(--color-secondary-text)] hover:text-[var(--color-primary-text)] hover:bg-[var(--color-card-bg)] disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            aria-label="Previous page"
          >
            <ChevronUp className="w-4 h-4" />
          </button>

          <span className="px-3 py-1.5 text-sm font-medium text-[var(--color-primary-text)]">
            Page {currentPage} of {totalPages}
          </span>

          <button
            onClick={() => onPageChange(currentPage + 1)}
            disabled={currentPage === totalPages}
            className="p-1.5 rounded-md text-[var(--color-secondary-text)] hover:text-[var(--color-primary-text)] hover:bg-[var(--color-card-bg)] disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            aria-label="Next page"
          >
            <ChevronDown className="w-4 h-4" />
          </button>
          <button
            onClick={() => onPageChange(totalPages)}
            disabled={currentPage === totalPages}
            className="p-1.5 rounded-md text-[var(--color-secondary-text)] hover:text-[var(--color-primary-text)] hover:bg-[var(--color-card-bg)] disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            aria-label="Last page"
          >
            <ChevronDown className="w-4 h-4 rotate-90" />
          </button>
        </div>
      </div>
    </div>
  );
};