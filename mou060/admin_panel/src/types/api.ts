// ERBS Admin Dashboard - API Types
// Based on the backend API documentation

export interface ApiResponse<T = unknown> {
  success: boolean;
  message: string;
  data?: T;
  error?: {
    code: string;
    details?: Array<{
      field: string;
      message: string;
    }>;
  };
}

export interface PaginationParams {
  page?: number;
  limit?: number;
}

export interface PaginatedResponse<T> {
  pagination: {
    page: number;
    limit: number;
    total: number;
    totalPages: number;
  };
  data: T[];
}

export interface ApiListResponse<T> extends ApiResponse<{
  items: T[];
  pagination: {
    page: number;
    limit: number;
    total: number;
    totalPages: number;
  };
}> {}

export interface ApiSingleResponse<T> extends ApiResponse<{
  [key: string]: T;
}> {}

// Filter types
export interface UserFilters extends PaginationParams {
  role?: 'CUSTOMER' | 'ADMIN';
  search?: string;
}

export interface StationFilters extends PaginationParams {
  name?: string;
}

export interface BicycleFilters extends PaginationParams {
  status?: 'AVAILABLE' | 'RENTED' | 'MAINTENANCE' | 'RETIRED';
  stationId?: string;
  minBattery?: number;
  search?: string;
}

export interface RentalFilters extends PaginationParams {
  status?: 'ACTIVE' | 'COMPLETED' | 'CANCELLED';
  userId?: string;
  bicycleId?: string;
}

export interface PaymentFilters extends PaginationParams {
  paymentStatus?: 'PENDING' | 'PAID' | 'FAILED' | 'CANCELLED';
  rentalId?: string;
  userId?: string;
}

// Auth types
export interface RegisterRequest {
  name: string;
  email: string;
  password: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface AuthResponse {
  user: {
    id: string;
    name: string;
    email: string;
    role: 'CUSTOMER' | 'ADMIN';
    createdAt: string;
    updatedAt: string;
  };
  token: string;
}

export interface UserProfile {
  id: string;
  name: string;
  email: string;
  role: 'CUSTOMER' | 'ADMIN';
  createdAt: string;
  updatedAt: string;
}

// User types
export interface User extends UserProfile {}

export interface AdminUserListParams extends UserFilters {}
export interface AdminUserListResponse extends PaginatedResponse<User> {}
export interface AdminUserDetailResponse extends ApiSingleResponse<User> {}

// Station types
export interface Station {
  id: string;
  name: string;
  address: string;
  latitude: number | null;
  longitude: number | null;
  createdAt: string;
  updatedAt: string;
}

export interface StationListParams extends StationFilters {}
export interface StationListResponse extends PaginatedResponse<Station> {}
export interface StationDetailResponse extends ApiSingleResponse<Station> {}

export interface CreateStationRequest {
  name: string;
  address: string;
  latitude?: number | null;
  longitude?: number | null;
}

export interface UpdateStationRequest {
  name?: string;
  address?: string;
  latitude?: number | null;
  longitude?: number | null;
}

// Bicycle types
export type BicycleType = 'classic' | 'city' | 'premium' | 'compact';
export type BicycleStatus = 'AVAILABLE' | 'RENTED' | 'MAINTENANCE' | 'RETIRED';

export interface BicycleStation {
  id: string;
  name: string;
}

export interface Bicycle {
  id: string;
  bicycleCode: string;
  bicycleType: BicycleType;
  batteryLevel: number;
  status: BicycleStatus;
  stationId: string | null;
  station: BicycleStation | null;
  createdAt: string;
  updatedAt: string;
}

export interface BicycleListParams extends BicycleFilters {}
export interface BicycleListResponse extends PaginatedResponse<Bicycle> {}
export interface BicycleDetailResponse extends ApiSingleResponse<Bicycle> {}

export interface CreateBicycleRequest {
  bicycleCode: string;
  bicycleType?: BicycleType;
  batteryLevel: number;
  stationId: string;
}

export interface UpdateBicycleRequest {
  bicycleCode?: string;
  bicycleType?: BicycleType;
  batteryLevel?: number;
  stationId?: string;
  status?: 'AVAILABLE' | 'MAINTENANCE';
}

export interface CreateBicycleResponse extends ApiResponse<{
  bicycle: Bicycle;
  qrToken: string;
}> {}

export interface QrTokenResponse extends ApiResponse<{
  bicycle: Bicycle;
  qrToken: string;
}> {}

// Rental types
export type RentalStatus = 'ACTIVE' | 'COMPLETED' | 'CANCELLED';

export interface RentalUser {
  id: string;
  name: string;
  email: string;
}

export interface RentalBicycle {
  id: string;
  bicycleCode: string;
  station: BicycleStation | null;
}

export interface RentalPayment {
  id: string;
  amount: number;
  currency: string;
  paymentMethod: string;
  paymentStatus: string;
  paidAt: string | null;
  createdAt: string;
}

export interface Rental {
  id: string;
  user: RentalUser;
  bicycle: RentalBicycle;
  startTime: string;
  endTime: string | null;
  durationMinutes: number | null;
  totalFee: number | null;
  status: RentalStatus;
  payments: RentalPayment[];
  createdAt: string;
  updatedAt: string;
}

export interface RentalListParams extends RentalFilters {}
export interface RentalListResponse extends PaginatedResponse<Rental> {}
export interface RentalDetailResponse extends ApiSingleResponse<Rental> {}

// Active rental (customer endpoint)
export interface ActiveRentalResponse extends ApiResponse<{
  rental: Rental | null;
}> {}

// Pricing types
export interface Pricing {
  id: string;
  unlockFee: number;
  pricePerMinute: number;
  maximumDailyFee: number | null;
  createdAt: string;
  updatedAt: string;
}

export interface PricingResponse extends ApiResponse<{
  pricing: Pricing;
}> {}

export interface UpdatePricingRequest {
  unlockFee: string;
  pricePerMinute: string;
  maximumDailyFee: string | null;
}

// Payment types
export type PaymentStatus = 'PENDING' | 'PAID' | 'FAILED' | 'CANCELLED';
export type PaymentMethod = 'STRIPE' | 'SIMULATED';

export interface Payment {
  id: string;
  rentalId: string;
  amount: number;
  currency: string;
  paymentMethod: PaymentMethod;
  paymentStatus: PaymentStatus;
  paidAt: string | null;
  createdAt: string;
  rental?: {
    id: string;
    status: RentalStatus;
    startTime: string;
    endTime: string | null;
    bicycle: {
      id: string;
      bicycleCode: string;
    };
  };
}

export interface PaymentListParams extends PaymentFilters {}
export interface PaymentListResponse extends PaginatedResponse<Payment> {}

// Dashboard stats types
export interface DashboardStats {
  users: {
    total: number;
    customers: number;
    admins: number;
  };
  stations: {
    total: number;
  };
  bicycles: {
    total: number;
    available: number;
    rented: number;
    maintenance: number;
    retired: number;
  };
  rentals: {
    total: number;
    active: number;
    completed: number;
    cancelled: number;
  };
  payments: {
    total: number;
    pending: number;
    paid: number;
    failed: number;
    paidAmount: string;
  };
}

export interface DashboardStatsResponse extends ApiResponse<{
  stats: DashboardStats;
}> {}

// Health check
export interface HealthResponse extends ApiResponse<{
  status: 'ok';
}> {}

// Webhook (Stripe)
export interface StripeWebhookResponse extends ApiResponse<{
  received: boolean;
}> {}