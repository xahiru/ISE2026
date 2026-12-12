import { z } from "zod";
import { paginationSchema } from "../../utils/pagination.js";

const bicycleCodeSchema = z
  .string()
  .trim()
  .min(1)
  .max(32)
  .regex(/^[A-Za-z0-9-]+$/)
  .transform((code) => code.toUpperCase());

const stationIdSchema = z.string().uuid();
const batteryLevelSchema = z.coerce.number().int().min(0).max(100);
const managedStatusSchema = z.enum(["AVAILABLE", "MAINTENANCE"]);
const bicycleTypeSchema = z.enum(["classic", "city", "premium", "compact"]);

export const bicycleIdParamsSchema = z.object({
  id: z.string().uuid(),
});

export const bicyclesQuerySchema = paginationSchema.extend({
  status: z.enum(["AVAILABLE", "RENTED", "MAINTENANCE", "RETIRED"]).optional(),
  stationId: stationIdSchema.optional(),
  minBattery: z.coerce.number().int().min(0).max(100).optional(),
  search: z.string().trim().min(1).max(32).optional(),
});

export const availableBicyclesQuerySchema = paginationSchema.extend({
  stationId: stationIdSchema.optional(),
  minBattery: z.coerce.number().int().min(0).max(100).optional(),
  search: z.string().trim().min(1).max(32).optional(),
});

export const createBicycleSchema = z
  .object({
    bicycleCode: bicycleCodeSchema,
    bicycleType: bicycleTypeSchema.optional(),
    batteryLevel: batteryLevelSchema,
    stationId: stationIdSchema,
    status: managedStatusSchema.optional(),
  })
  .strict();

export const updateBicycleSchema = z
  .object({
    bicycleCode: bicycleCodeSchema.optional(),
    bicycleType: bicycleTypeSchema.optional(),
    batteryLevel: batteryLevelSchema.optional(),
    stationId: stationIdSchema.optional(),
    status: managedStatusSchema.optional(),
  })
  .strict()
  .refine((value) => Object.keys(value).length > 0, {
    message: "At least one bicycle field must be provided",
  });
