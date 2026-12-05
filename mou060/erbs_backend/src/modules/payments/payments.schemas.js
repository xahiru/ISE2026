import { z } from "zod";
import { paginationSchema } from "../../utils/pagination.js";

export const paymentRentalIdParamsSchema = z.object({
  rentalId: z.string().uuid(),
});

export const paymentRequestSchema = z
  .object({
    simulateFailure: z.boolean().default(false),
  })
  .strict()
  .default({});

export const paymentHistoryQuerySchema = paginationSchema.extend({
  paymentStatus: z.enum(["PENDING", "PAID", "FAILED"]).optional(),
});

export const adminPaymentsQuerySchema = paginationSchema.extend({
  paymentStatus: z.enum(["PENDING", "PAID", "FAILED"]).optional(),
  rentalId: z.string().uuid().optional(),
  userId: z.string().uuid().optional(),
});
