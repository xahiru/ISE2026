import Stripe from "stripe";
import { env } from "./env.js";
import { ApiError } from "../utils/ApiError.js";

const stripe = new Stripe(env.STRIPE_SECRET_KEY);

function mapStripeError(error) {
  if (error instanceof Stripe.errors.StripeError) {
    return new ApiError(
      502,
      "Payment provider request failed",
      "PAYMENT_PROVIDER_ERROR",
    );
  }
  return error;
}

export const stripeClientSettings = Object.freeze({
  publishableKey: env.STRIPE_PUBLISHABLE_KEY,
  currency: env.STRIPE_CURRENCY,
});

export async function createStripePaymentIntent(params, options = {}) {
  try {
    return await stripe.paymentIntents.create(params, options);
  } catch (error) {
    throw mapStripeError(error);
  }
}

export async function retrieveStripePaymentIntent(paymentIntentId) {
  try {
    return await stripe.paymentIntents.retrieve(paymentIntentId);
  } catch (error) {
    throw mapStripeError(error);
  }
}

export function constructStripeWebhookEvent(rawBody, signature) {
  try {
    return stripe.webhooks.constructEvent(
      rawBody,
      signature,
      env.STRIPE_WEBHOOK_SECRET,
    );
  } catch (error) {
    if (error instanceof Stripe.errors.StripeSignatureVerificationError) {
      throw new ApiError(
        400,
        "Invalid Stripe webhook signature",
        "STRIPE_WEBHOOK_SIGNATURE_INVALID",
      );
    }
    throw mapStripeError(error);
  }
}
