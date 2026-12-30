// ERBS Admin Dashboard - Validation Utilities
import { z } from 'zod';

export const uuidSchema = z.string().uuid();

/**
 * Email validation
 */
export const emailSchema = z.string().min(1, 'Email is required').email('Invalid email address');

/**
 * Password validation
 */
export const passwordSchema = z
  .string()
  .min(8, 'Password must be at least 8 characters')
  .regex(/[A-Z]/, 'Password must contain at least one uppercase letter')
  .regex(/[a-z]/, 'Password must contain at least one lowercase letter')
  .regex(/[0-9]/, 'Password must contain at least one number');

/**
 * Name validation
 */
export const nameSchema = z.string().min(1, 'Name is required').max(100, 'Name is too long');

/**
 * Bicycle code validation
 */
export const bicycleCodeSchema = z
  .string()
  .min(1, 'Bicycle code is required')
  .max(50, 'Bicycle code is too long')
  .regex(/^[A-Z0-9-]+$/, 'Bicycle code can only contain uppercase letters, numbers, and hyphens');

/**
 * Battery level validation
 */
export const batteryLevelSchema = z
  .number()
  .min(0, 'Battery level must be at least 0')
  .max(100, 'Battery level cannot exceed 100');

/**
 * Station name validation
 */
export const stationNameSchema = z.string().min(1, 'Station name is required').max(100, 'Station name is too long');

/**
 * Station address validation
 */
export const stationAddressSchema = z.string().min(1, 'Address is required').max(200, 'Address is too long');

/**
 * Coordinate validation
 */
export const latitudeSchema = z.number().min(-90, 'Latitude must be between -90 and 90').max(90, 'Latitude must be between -90 and 90').nullable();
export const longitudeSchema = z.number().min(-180, 'Longitude must be between -180 and 180').max(180, 'Longitude must be between -180 and 180').nullable();

/**
 * Pricing validation
 */
export const pricingSchema = z.object({
  unlockFee: z.string().min(1, 'Unlock fee is required').regex(/^\d+(\.\d{1,2})?$/, 'Invalid amount format'),
  pricePerMinute: z.string().min(1, 'Price per minute is required').regex(/^\d+(\.\d{1,4})?$/, 'Invalid amount format'),
  maximumDailyFee: z.string().nullable().refine(
    (val) => val === null || val === '' || /^\d+(\.\d{1,2})?$/.test(val),
    'Invalid amount format'
  ),
});

/**
 * Login form schema
 */
export const loginSchema = z.object({
  email: emailSchema,
  password: z.string().min(1, 'Password is required'),
});

/**
 * Register form schema
 */
export const registerSchema = z.object({
  name: nameSchema,
  email: emailSchema,
  password: passwordSchema,
});

/**
 * Create bicycle form schema
 */
export const createBicycleSchema = z.object({
  bicycleCode: bicycleCodeSchema,
  bicycleType: z.enum(['classic', 'city', 'premium', 'compact']),
  batteryLevel: batteryLevelSchema,
  stationId: z.string().uuid('Invalid station ID'),
});

/**
 * Update bicycle form schema
 */
export const updateBicycleSchema = z.object({
  bicycleCode: bicycleCodeSchema.optional(),
  bicycleType: z.enum(['classic', 'city', 'premium', 'compact']).optional(),
  batteryLevel: batteryLevelSchema.optional(),
  stationId: z.string().uuid('Invalid station ID').optional(),
  status: z.enum(['AVAILABLE', 'MAINTENANCE']).optional(),
}).refine((data) => Object.keys(data).length > 0, 'At least one field is required');

/**
 * Create station form schema
 */
export const createStationSchema = z.object({
  name: stationNameSchema,
  address: stationAddressSchema,
  latitude: latitudeSchema,
  longitude: longitudeSchema,
});

/**
 * Update station form schema
 */
export const updateStationSchema = z.object({
  name: stationNameSchema.optional(),
  address: stationAddressSchema.optional(),
  latitude: latitudeSchema,
  longitude: longitudeSchema,
}).refine((data) => Object.keys(data).length > 0, 'At least one field is required');

/**
 * Update user form schema (admin)
 */
export const updateUserSchema = z.object({
  name: nameSchema.optional(),
  email: emailSchema.optional(),
}).refine((data) => Object.keys(data).length > 0, 'At least one field is required');

/**
 * Type inference helpers
 */
export type LoginFormData = z.infer<typeof loginSchema>;
export type RegisterFormData = z.infer<typeof registerSchema>;
export type CreateBicycleFormData = z.infer<typeof createBicycleSchema>;
export type UpdateBicycleFormData = z.infer<typeof updateBicycleSchema>;
export type CreateStationFormData = z.infer<typeof createStationSchema>;
export type UpdateStationFormData = z.infer<typeof updateStationSchema>;
export type UpdateUserFormData = z.infer<typeof updateUserSchema>;
export type PricingFormData = z.infer<typeof pricingSchema>;