// ERBS Admin Dashboard - Pricing Service
import { api } from './api';
import type { Pricing, UpdatePricingRequest } from '../types/api';

export const pricingService = {
  // Get current pricing
  get: async () => {
    const response = await api.get<{ pricing: Pricing }>('/pricing');
    return response.data;
  },

  // Update pricing (admin)
  update: async (data: UpdatePricingRequest) => {
    const response = await api.patch<{ pricing: Pricing }>('/admin/pricing', data);
    return response.data;
  },
};

export default pricingService;