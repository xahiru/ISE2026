import { beforeEach, describe, expect, it, vi } from "vitest";

const stripeMocks = vi.hoisted(() => ({
  createPaymentIntent: vi.fn(),
  constructWebhookEvent: vi.fn(),
  StripeError: class StripeError extends Error {},
  StripeSignatureVerificationError: class StripeSignatureVerificationError extends Error {},
}));

vi.mock("stripe", () => ({
  default: class StripeMock {
    static errors = {
      StripeError: stripeMocks.StripeError,
      StripeSignatureVerificationError:
        stripeMocks.StripeSignatureVerificationError,
    };

    constructor() {
      return {
        paymentIntents: { create: stripeMocks.createPaymentIntent },
        webhooks: { constructEvent: stripeMocks.constructWebhookEvent },
      };
    }
  },
}));

import { parseEnvironment } from "../src/config/env.js";
import {
  constructStripeWebhookEvent,
  createStripePaymentIntent,
  stripeClientSettings,
} from "../src/config/stripe.js";

const validEnvironment = {
  NODE_ENV: "test",
  JWT_SECRET: "test-secret-with-more-than-32-characters",
  DATABASE_URL: "postgresql://test:test@localhost:5432/ebrs_test?schema=public",
  DIRECT_URL: "postgresql://test:test@localhost:5432/ebrs_test?schema=public",
  CLIENT_ORIGINS: "http://localhost:3000",
  STRIPE_SECRET_KEY: "sk_test_placeholder",
  STRIPE_PUBLISHABLE_KEY: "pk_test_placeholder",
  STRIPE_WEBHOOK_SECRET: "whsec_placeholder",
  STRIPE_CURRENCY: "CNY",
};

describe("Stripe environment configuration", () => {
  it("normalizes the configured currency", () => {
    expect(parseEnvironment(validEnvironment).STRIPE_CURRENCY).toBe("cny");
  });

  it.each([
    ["STRIPE_SECRET_KEY", { STRIPE_SECRET_KEY: "sk_live_placeholder" }],
    ["STRIPE_PUBLISHABLE_KEY", { STRIPE_PUBLISHABLE_KEY: "pk_live_placeholder" }],
  ])("rejects a live key for %s", (_key, overrides) => {
    expect(() => parseEnvironment({ ...validEnvironment, ...overrides })).toThrow(
      /Stripe Test Mode/,
    );
  });

  it.each([
    "STRIPE_SECRET_KEY",
    "STRIPE_PUBLISHABLE_KEY",
    "STRIPE_WEBHOOK_SECRET",
  ])("requires %s", (key) => {
    const missingSetting = { ...validEnvironment };
    delete missingSetting[key];

    expect(() => parseEnvironment(missingSetting)).toThrow(new RegExp(key));
  });

  it("rejects malformed currency", () => {
    expect(() =>
      parseEnvironment({ ...validEnvironment, STRIPE_CURRENCY: "US" }),
    ).toThrow(/3-letter ISO 4217 code/);
  });

  it.each([
    ["STRIPE_SECRET_KEY", "sk_test_replace_with_test_secret_key"],
    ["STRIPE_PUBLISHABLE_KEY", "pk_test_replace_with_test_publishable_key"],
    ["STRIPE_WEBHOOK_SECRET", "whsec_replace_with_test_webhook_secret"],
  ])("rejects example placeholder values for %s", (key, value) => {
    expect(() =>
      parseEnvironment({ ...validEnvironment, [key]: value }),
    ).toThrow(/configured with a real/);
  });
});

describe("Stripe client wrapper", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("creates a PaymentIntent using the supplied request parameters and options", async () => {
    const params = { amount: 1250, currency: "cny" };
    const options = { idempotencyKey: "test-payment-idempotency-key" };
    const paymentIntent = { id: "pi_test_placeholder" };
    stripeMocks.createPaymentIntent.mockResolvedValue(paymentIntent);

    await expect(createStripePaymentIntent(params, options)).resolves.toBe(
      paymentIntent,
    );
    expect(stripeMocks.createPaymentIntent).toHaveBeenCalledWith(params, options);
  });

  it("maps Stripe API errors to a safe application error", async () => {
    stripeMocks.createPaymentIntent.mockRejectedValue(
      new stripeMocks.StripeError("sensitive provider response"),
    );

    await expect(createStripePaymentIntent({ amount: 1250 })).rejects.toMatchObject({
      statusCode: 502,
      message: "Payment provider request failed",
      code: "PAYMENT_PROVIDER_ERROR",
    });
  });

  it("constructs webhook events from the raw body and signature", () => {
    const rawBody = Buffer.from('{"id":"evt_test_placeholder"}');
    const event = { id: "evt_test_placeholder" };
    stripeMocks.constructWebhookEvent.mockReturnValue(event);

    expect(constructStripeWebhookEvent(rawBody, "test-signature")).toBe(event);
    expect(stripeMocks.constructWebhookEvent).toHaveBeenCalledWith(
      rawBody,
      "test-signature",
      process.env.STRIPE_WEBHOOK_SECRET,
    );
  });

  it("maps signature errors without exposing provider details", () => {
    stripeMocks.constructWebhookEvent.mockImplementation(() => {
      throw new stripeMocks.StripeSignatureVerificationError(
        "sensitive signature details",
      );
    });

    expect(() =>
      constructStripeWebhookEvent(Buffer.from("{}"), "invalid-signature"),
    ).toThrow(
      expect.objectContaining({
        statusCode: 400,
        message: "Invalid Stripe webhook signature",
        code: "STRIPE_WEBHOOK_SIGNATURE_INVALID",
      }),
    );
  });

  it("exposes publishable settings without exposing the secret key", () => {
    expect(stripeClientSettings).toEqual({
      publishableKey: process.env.STRIPE_PUBLISHABLE_KEY,
      currency: "cny",
    });
    expect(stripeClientSettings).not.toHaveProperty("secretKey");
    expect(stripeClientSettings).not.toHaveProperty("webhookSecret");
  });
});
