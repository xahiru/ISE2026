// ERBS Admin Dashboard - Dashboard Service
import { api } from './api';
import type { DashboardStats } from '../types/api';

export const dashboardService = {
  // Get dashboard statistics
  getStats: async () => {
    const response = await api.get<{ stats: DashboardStats }>('/admin/dashboard/stats');
    return response.data;
  },
};

export default dashboardService;