import { z } from "zod";
import { paginationSchema } from "../../utils/pagination.js";

const emailSchema = z
  .string()
  .trim()
  .email()
  .max(320)
  .transform((email) => email.toLowerCase());

export const userIdParamsSchema = z.object({
  id: z.string().uuid(),
});

export const updateUserProfileSchema = z
  .object({
    name: z.string().trim().min(1).max(120).optional(),
    email: emailSchema.optional(),
  })
  .strict()
  .refine((value) => Object.keys(value).length > 0, {
    message: "At least one profile field must be provided",
  });

export const adminUsersQuerySchema = paginationSchema.extend({
  role: z.enum(["CUSTOMER", "ADMIN"]).optional(),
  search: z.string().trim().min(1).max(120).optional(),
});
