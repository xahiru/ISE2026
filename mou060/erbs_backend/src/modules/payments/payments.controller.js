import { successResponse } from "../../utils/ApiResponse.js";
import { constructStripeWebhookEvent } from "../../config/stripe.js";
import { ApiError } from "../../utils/ApiError.js";
import {
  createPaymentIntentForRental,
  getCustomerPaymentHistory,
  getRentalPaymentStatusForUser,
  listAdminPayments,
  processStripeWebhookEvent,
} from "./payments.service.js";

export async function createPaymentIntent(req, res) {
  const paymentIntent = await createPaymentIntentForRental(
    req.validated.params.rentalId,
    req.user.id,
  );
  return successResponse(res, 200, "Payment intent created", paymentIntent);
}

export async function getRentalPaymentStatus(req, res) {
  const payment = await getRentalPaymentStatusForUser(
    req.validated.params.rentalId,
    req.user.id,
    req.user.role,
  );
  return successResponse(res, 200, "Payment status", { payment });
}

export async function getPaymentHistory(req, res) {
  const result = await getCustomerPaymentHistory(
    req.user.id,
    req.validated.query,
  );
  return successResponse(res, 200, "Payment history", result);
}

export async function getAdminPaymentHistory(req, res) {
  const result = await listAdminPayments(req.validated.query);
  return successResponse(res, 200, "Payments", result);
}

export async function handleStripeWebhook(req, res) {
  const signature = req.get("stripe-signature");
  if (!signature || !Buffer.isBuffer(req.body)) {
    throw new ApiError(
      400,
      "Invalid Stripe webhook request",
      "STRIPE_WEBHOOK_SIGNATURE_INVALID",
    );
  }

  const event = constructStripeWebhookEvent(req.body, signature);
  const result = await processStripeWebhookEvent(event);
  return successResponse(res, 200, "Stripe webhook received", result);
}
