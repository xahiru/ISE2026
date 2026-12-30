// ERBS Admin Dashboard - Bicycles Service
import { api } from './api';
import type { Bicycle, BicycleFilters, CreateBicycleRequest, UpdateBicycleRequest } from '../types/api';

interface BicycleListData {
  bicycles: Bicycle[];
  pagination: {
    page: number;
    limit: number;
    total: number;
    totalPages: number;
  };
}

export const bicyclesService = {
  // List bicycles
  list: async (params?: BicycleFilters) => {
    const response = await api.get<BicycleListData>('/bicycles', { params });
    const body = response.data;
    return {
      ...body,
      data: body.data
        ? { items: body.data.bicycles, pagination: body.data.pagination }
        : undefined,
    };
  },

  // List available bicycles
  listAvailable: async (params?: Omit<BicycleFilters, 'status'>) => {
    const response = await api.get<BicycleListData>('/bicycles/available', { params });
    const body = response.data;
    return {
      ...body,
      data: body.data
        ? { items: body.data.bicycles, pagination: body.data.pagination }
        : undefined,
    };
  },

  // Get bicycle details
  get: async (id: string) => {
    const response = await api.get<{ bicycle: Bicycle }>(`/bicycles/${id}`);
    return response.data;
  },

  // Create bicycle (admin)
  create: async (data: CreateBicycleRequest) => {
    const response = await api.post<{ bicycle: Bicycle; qrToken: string }>('/admin/bicycles', data);
    return response.data;
  },

  // Rotate QR token (admin)
  rotateQrToken: async (id: string) => {
    const response = await api.post<{ bicycle: Bicycle; qrToken: string }>(`/admin/bicycles/${id}/qr-token`);
    return response.data;
  },

  // Update bicycle (admin)
  update: async (id: string, data: UpdateBicycleRequest) => {
    const response = await api.patch<{ bicycle: Bicycle }>(`/admin/bicycles/${id}`, data);
    return response.data;
  },

  // Delete/retire bicycle (admin)
  delete: async (id: string) => {
    const response = await api.delete<{ bicycle: Bicycle }>(`/admin/bicycles/${id}`);
    return response.data;
  },
};

export default bicyclesService;