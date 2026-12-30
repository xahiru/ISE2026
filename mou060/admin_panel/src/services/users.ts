// ERBS Admin Dashboard - Users Service
import { api } from './api';
import type { User, UserFilters } from '../types/api';

interface AdminUserListData {
  users: User[];
  pagination: {
    page: number;
    limit: number;
    total: number;
    totalPages: number;
  };
}

export const usersService = {
  // List users (admin)
  list: async (params?: UserFilters) => {
    const response = await api.get<AdminUserListData>('/admin/users', { params });
    const body = response.data;
    return {
      ...body,
      data: body.data
        ? { items: body.data.users, pagination: body.data.pagination }
        : undefined,
    };
  },

  // Get user details (admin)
  get: async (id: string) => {
    const response = await api.get<{ user: User }>(`/admin/users/${id}`);
    return response.data;
  },

  // Update user (admin) - name and email only
  update: async (id: string, data: { name?: string; email?: string }) => {
    const response = await api.patch<{ user: User }>(`/admin/users/${id}`, data);
    return response.data;
  },
};

export default usersService;