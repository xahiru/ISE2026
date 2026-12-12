// ERBS Admin Dashboard - Stations Service
import { api } from './api';
import type { Station, StationFilters, CreateStationRequest, UpdateStationRequest } from '../types/api';

interface StationListData {
  stations: Station[];
  pagination: {
    page: number;
    limit: number;
    total: number;
    totalPages: number;
  };
}

export const stationsService = {
  // List stations
  list: async (params?: StationFilters) => {
    const response = await api.get<StationListData>('/stations', { params });
    const body = response.data;
    return {
      ...body,
      data: body.data
        ? { items: body.data.stations, pagination: body.data.pagination }
        : undefined,
    };
  },

  // Get station details
  get: async (id: string) => {
    const response = await api.get<{ station: Station }>(`/stations/${id}`);
    return response.data;
  },

  // Create station (admin)
  create: async (data: CreateStationRequest) => {
    const response = await api.post<{ station: Station }>('/admin/stations', data);
    return response.data;
  },

  // Update station (admin)
  update: async (id: string, data: UpdateStationRequest) => {
    const response = await api.patch<{ station: Station }>(`/admin/stations/${id}`, data);
    return response.data;
  },

  // Delete station (admin)
  delete: async (id: string) => {
    const response = await api.delete<{ station: Station }>(`/admin/stations/${id}`);
    return response.data;
  },
};

export default stationsService;