// ERBS Admin Dashboard - Auth Service
import { api } from './api';
import type {
  RegisterRequest,
  LoginRequest,
  AuthResponse,
  UserProfile,
} from '../types/api';

export const authService = {
  // Register new user (customer)
  register: async (data: RegisterRequest) => {
    const response = await api.post<AuthResponse>('/auth/register', data);
    return response.data;
  },

  // Login user
  login: async (data: LoginRequest) => {
    const response = await api.post<AuthResponse>('/auth/login', data);
    return response.data;
  },

  // Logout (stateless)
  logout: async () => {
    const response = await api.post<{ revoked: boolean }>('/auth/logout');
    return response.data;
  },

  // Get current user profile
  me: async () => {
    const response = await api.get<{ user: UserProfile }>('/auth/me');
    return response.data;
  },

  // Update current user profile
  updateProfile: async (data: { name?: string; email?: string }) => {
    const response = await api.patch<{ user: UserProfile }>('/users/me', data);
    return response.data;
  },
};

export default authService;