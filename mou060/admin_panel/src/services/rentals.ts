// ERBS Admin Dashboard - Rentals Service
import { api } from './api';
import type { Rental, RentalFilters } from '../types/api';

interface RentalListData {
  rentals: Rental[];
  pagination: {
    page: number;
    limit: number;
    total: number;
    totalPages: number;
  };
}

export const rentalsService = {
  // List rentals (admin)
  list: async (params?: RentalFilters) => {
    const response = await api.get<RentalListData>('/admin/rentals', { params });
    const body = response.data;
    return {
      ...body,
      data: body.data
        ? { items: body.data.rentals, pagination: body.data.pagination }
        : undefined,
    };
  },

  // Get rental details (admin)
  get: async (id: string) => {
    const response = await api.get<{ rental: Rental }>(`/admin/rentals/${id}`);
    return response.data;
  },
};

export default rentalsService;