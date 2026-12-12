// ERBS Admin Dashboard - Payments Service
import { api } from './api';
import type { Payment, PaymentFilters } from '../types/api';

interface PaymentListData {
  payments: Payment[];
  pagination: {
    page: number;
    limit: number;
    total: number;
    totalPages: number;
  };
}

export const paymentsService = {
  // List payments (admin)
  list: async (params?: PaymentFilters) => {
    const response = await api.get<PaymentListData>('/admin/payments', { params });
    const body = response.data;
    return {
      ...body,
      data: body.data
        ? { items: body.data.payments, pagination: body.data.pagination }
        : undefined,
    };
  },
};

export default paymentsService;