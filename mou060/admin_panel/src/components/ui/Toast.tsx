// ERBS Admin Dashboard - Toast Component
import { useEffect, useState, createContext, useContext, useCallback, ReactNode } from 'react';
import { createPortal } from 'react-dom';
import { X, CheckCircle, AlertCircle, AlertTriangle, Info } from 'lucide-react';
import { clsx } from 'clsx';

export type ToastType = 'success' | 'error' | 'warning' | 'info';

export interface Toast {
  id: string;
  type: ToastType;
  title: string;
  message?: string;
  duration?: number;
}

interface ToastProps {
  toast: Toast;
  onClose: (id: string) => void;
}

const icons: Record<ToastType, React.ReactNode> = {
  success: <CheckCircle className="w-5 h-5 text-[var(--color-success)] flex-shrink-0" />,
  error: <AlertCircle className="w-5 h-5 text-[var(--color-error)] flex-shrink-0" />,
  warning: <AlertTriangle className="w-5 h-5 text-[var(--color-warning)] flex-shrink-0" />,
  info: <Info className="w-5 h-5 text-[var(--color-info)] flex-shrink-0" />,
};

const typeStyles: Record<ToastType, string> = {
  success: 'bg-[var(--color-success-light)] border-l-4 border-[var(--color-success)]',
  error: 'bg-[var(--color-error-light)] border-l-4 border-[var(--color-error)]',
  warning: 'bg-[var(--color-warning-light)] border-l-4 border-[var(--color-warning)]',
  info: 'bg-[var(--color-info-light)] border-l-4 border-[var(--color-info)]',
};

export const ToastItem = ({ toast, onClose }: ToastProps) => {
  const [isVisible, setIsVisible] = useState(true);

  useEffect(() => {
    const duration = toast.duration ?? 5000;
    const timer = setTimeout(() => {
      setIsVisible(false);
      setTimeout(() => onClose(toast.id), 300);
    }, duration);
    return () => clearTimeout(timer);
  }, [toast, onClose]);

  if (!isVisible) return null;

  return createPortal(
    <div
      className={clsx(
        'fixed bottom-6 right-6 z-[var(--z-toast)] min-w-[300px] max-w-[450px] rounded-lg shadow-xl p-4 animate-slide-in-right',
        typeStyles[toast.type]
      )}
      role="alert"
      aria-live="polite"
    >
      <div className="flex gap-3">
        <div className="flex-shrink-0">{icons[toast.type]}</div>
        <div className="flex-1 min-w-0">
          <p className="text-sm font-medium text-[var(--color-primary-text)]">{toast.title}</p>
          {toast.message && (
            <p className="text-sm text-[var(--color-secondary-text)] mt-0.5">{toast.message}</p>
          )}
        </div>
        <button
          onClick={() => {
            setIsVisible(false);
            setTimeout(() => onClose(toast.id), 300);
          }}
          className="flex-shrink-0 p-1 rounded hover:bg-black/10 transition-colors"
          aria-label="Dismiss"
        >
          <X className="w-4 h-4 text-[var(--color-tertiary-text)]" />
        </button>
      </div>
    </div>,
    document.body
  );
};

// Toast Container for managing multiple toasts
interface ToastContainerProps {
  toasts: Toast[];
  onClose: (id: string) => void;
}

export const ToastContainer = ({ toasts, onClose }: ToastContainerProps) => {
  return (
    <>
      {toasts.map((toast) => (
        <ToastItem key={toast.id} toast={toast} onClose={onClose} />
      ))}
    </>
  );
}

// Hook for using toasts
interface ToastContextType {
  toasts: Toast[];
  showToast: (toast: Omit<Toast, 'id'>) => void;
  hideToast: (id: string) => void;
}

const ToastContext = createContext<ToastContextType | undefined>(undefined);

export const ToastProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [toasts, setToasts] = useState<Toast[]>([]);

  const showToast = useCallback((toast: Omit<Toast, 'id'>) => {
    const id = Math.random().toString(36).substring(2, 9);
    setToasts((prev) => [...prev, { ...toast, id }]);
  }, []);

  const hideToast = useCallback((id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  return (
    <ToastContext.Provider value={{ toasts, showToast, hideToast }}>
      {children}
      <ToastContainer toasts={toasts} onClose={hideToast} />
    </ToastContext.Provider>
  );
};

export const useToast = () => {
  const context = useContext(ToastContext);
  if (!context) {
    throw new Error('useToast must be used within a ToastProvider');
  }
  return context;
};