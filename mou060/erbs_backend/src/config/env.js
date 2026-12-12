import "dotenv/config";
import { z } from "zod";

const envSchema = z.object({
  NODE_ENV: z.enum(["development", "test", "production"]).default("development"),
  PORT: z.coerce.number().int().min(1).max(65535).default(5000),
  JWT_SECRET: z
    .string()
    .min(32, "JWT_SECRET must contain at least 32 characters")
    .refine(
      (value) => !value.includes("replace-with"),
      "JWT_SECRET must be replaced with a real secret",
    ),
  JWT_EXPIRES_IN: z
    .string()
    .regex(/^[1-9]\d*(s|m|h|d|w)$/, "JWT_EXPIRES_IN must be a positive duration such as 1d")
    .default("1d"),
  DATABASE_URL: z
    .string()
    .url()
    .refine(
      (value) => value.startsWith("postgresql://") || value.startsWith("postgres://"),
      "DATABASE_URL must use the PostgreSQL protocol",
    ),
  DIRECT_URL: z
    .string()
    .url()
    .refine(
      (value) => value.startsWith("postgresql://") || value.startsWith("postgres://"),
      "DIRECT_URL must use the PostgreSQL protocol",
    ),
  CLIENT_ORIGINS: z
    .string()
    .min(1)
    .transform((value) =>
      value
        .split(",")
        .map((origin) => origin.trim())
        .filter(Boolean),
    ),
  STRIPE_SECRET_KEY: z
    .string()
    .min(1)
    .refine(
      (value) => value.startsWith("sk_test_"),
      "STRIPE_SECRET_KEY must be a Stripe Test Mode secret key",
    )
    .refine(
      (value) => !value.includes("replace_with"),
      "STRIPE_SECRET_KEY must be configured with a real test key",
    ),
  STRIPE_PUBLISHABLE_KEY: z
    .string()
    .min(1)
    .refine(
      (value) => value.startsWith("pk_test_"),
      "STRIPE_PUBLISHABLE_KEY must be a Stripe Test Mode publishable key",
    )
    .refine(
      (value) => !value.includes("replace_with"),
      "STRIPE_PUBLISHABLE_KEY must be configured with a real test key",
    ),
  STRIPE_WEBHOOK_SECRET: z
    .string()
    .min(1)
    .refine(
      (value) => value.startsWith("whsec_"),
      "STRIPE_WEBHOOK_SECRET must be a Stripe webhook signing secret",
    )
    .refine(
      (value) => !value.includes("replace_with"),
      "STRIPE_WEBHOOK_SECRET must be configured with a real signing secret",
    ),
  STRIPE_CURRENCY: z
    .string()
    .trim()
    .regex(/^[A-Za-z]{3}$/, "STRIPE_CURRENCY must be a 3-letter ISO 4217 code")
    .transform((value) => value.toLowerCase()),
});

export function parseEnvironment(environment) {
  const result = envSchema.safeParse(environment);
  if (!result.success) {
    const details = result.error.issues
      .map((issue) => `${issue.path.join(".")}: ${issue.message}`)
      .join("; ");

    throw new Error(`Invalid environment configuration: ${details}`);
  }
  return result.data;
}

export const env = parseEnvironment(process.env);
