// ERBS Admin Dashboard - API Hook
import { useState, useEffect, useCallback, useRef } from 'react';
import type { ApiResponse } from '../types/api';

interface UseApiOptions<T> {
  immediate?: boolean;
  onSuccess?: (data: T) => void;
  onError?: (error: Error) => void;
}

interface UseApiResult<T, Args extends unknown[]> {
  data: T | null;
  error: Error | null;
  isLoading: boolean;
  isError: boolean;
  execute: (...args: Args) => Promise<T | null>;
  reset: () => void;
}

export function useApi<T, Args extends unknown[]>(
  apiCall: (...args: Args) => Promise<ApiResponse<T>>,
  options: UseApiOptions<T> = {}
): UseApiResult<T, Args> {
  const { immediate = false, onSuccess, onError } = options;
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<Error | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  const execute = useCallback(
    async (...args: Args): Promise<T | null> => {
      setIsLoading(true);
      setError(null);

      try {
        const response = await apiCall(...args);
        if (response.success && response.data) {
          setData(response.data as T);
          onSuccess?.(response.data as T);
          return response.data as T;
        } else {
          const err = new Error(response.message || 'API request failed');
          setError(err);
          onError?.(err);
          return null;
        }
      } catch (err) {
        const error = err instanceof Error ? err : new Error('Unknown error');
        setError(error);
        onError?.(error);
        return null;
      } finally {
        setIsLoading(false);
      }
    },
    [apiCall, onSuccess, onError]
  );

  const reset = useCallback(() => {
    setData(null);
    setError(null);
    setIsLoading(false);
  }, []);

  useEffect(() => {
    if (immediate) {
      // eslint-disable-next-line @typescript-eslint/no-explicit-any
      execute(...([] as unknown as Args));
    }
  }, [execute, immediate]);

  return {
    data,
    error,
    isLoading,
    isError: !!error,
    execute,
    reset,
  };
}

// Hook for paginated list data
export interface UsePaginatedApiOptions<T, Params extends object = Record<string, unknown>>
  extends UseApiOptions<{ items: T[]; pagination: any }> {
  initialParams?: Partial<Params>;
}

export interface UsePaginatedApiResult<T, Params extends object = Record<string, unknown>> {
  items: T[];
  pagination: {
    page: number;
    limit: number;
    total: number;
    totalPages: number;
  } | null;
  error: Error | null;
  isLoading: boolean;
  isError: boolean;
  fetch: (params?: Partial<Params>) => Promise<void>;
  setParams: (params: Partial<Params>) => void;
  params: Params;
  reset: () => void;
}

export function usePaginatedApi<T, Params extends object = Record<string, unknown>>(
  apiCall: (params: Params) => Promise<ApiResponse<{ items: T[]; pagination: any }>>,
  options: UsePaginatedApiOptions<T, Params> = {}
): UsePaginatedApiResult<T, Params> {
  const { initialParams = {}, onSuccess, onError } = options;
  const apiCallRef = useRef(apiCall);
  const onSuccessRef = useRef(onSuccess);
  const onErrorRef = useRef(onError);
  useEffect(() => {
    apiCallRef.current = apiCall;
    onSuccessRef.current = onSuccess;
    onErrorRef.current = onError;
  }, [apiCall, onSuccess, onError]);
  const [items, setItems] = useState<T[]>([]);
  const [pagination, setPagination] = useState<{
    page: number;
    limit: number;
    total: number;
    totalPages: number;
  } | null>(null);
  const [error, setError] = useState<Error | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [params, setParamsState] = useState<Params>(initialParams as Params);
  const paramsRef = useRef(params);

  const fetch = useCallback(
    async (newParams?: Partial<Params>) => {
      const mergedParams = { ...paramsRef.current, ...newParams } as Params;
      paramsRef.current = mergedParams;
      setParamsState(mergedParams);
      setIsLoading(true);
      setError(null);

      try {
        const response = await apiCallRef.current(mergedParams);
        if (response.success && response.data) {
          const { items: newItems, pagination: newPagination } = response.data;
          setItems(newItems);
          setPagination(newPagination);
          onSuccessRef.current?.(response.data);
        } else {
          const err = new Error(response.message || 'API request failed');
          setError(err);
          onErrorRef.current?.(err);
        }
      } catch (err) {
        const error = err instanceof Error ? err : new Error('Unknown error');
        setError(error);
        onErrorRef.current?.(error);
      } finally {
        setIsLoading(false);
      }
    },
    []
  );

  const setParams = useCallback((newParams: Partial<Params>) => {
    const updatedParams = { ...paramsRef.current, ...newParams } as Params;
    paramsRef.current = updatedParams;
    setParamsState(updatedParams);
  }, []);

  const reset = useCallback(() => {
    setItems([]);
    setPagination(null);
    setError(null);
    setIsLoading(false);
    paramsRef.current = initialParams as Params;
    setParamsState(paramsRef.current);
  }, [initialParams]);

  return {
    items,
    pagination,
    error,
    isLoading,
    isError: !!error,
    fetch,
    setParams,
    params,
    reset,
  };
}