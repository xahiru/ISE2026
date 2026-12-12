import { z } from "zod";
import { paginationSchema } from "../../utils/pagination.js";

const qrCodeSchema = z.string().trim().min(1).max(256);

export const scanRentalSchema = z
  .object({
    qrCode: qrCodeSchema,
  })
  .strict();

export const startRentalSchema = scanRentalSchema;

export const rentalIdParamsSchema = z.object({
  id: z.string().uuid(),
});

export const rentalHistoryQuerySchema = paginationSchema.extend({
  status: z.enum(["ACTIVE", "COMPLETED", "CANCELLED"]).optional(),
});

export const adminRentalsQuerySchema = paginationSchema.extend({
  status: z.enum(["ACTIVE", "COMPLETED", "CANCELLED"]).optional(),
  userId: z.string().uuid().optional(),
  bicycleId: z.string().uuid().optional(),
});
