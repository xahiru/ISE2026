import { prisma } from "../../config/database.js";
import {
  createStripePaymentIntent,
  retrieveStripePaymentIntent,
  stripeClientSettings,
} from "../../config/stripe.js";
import { ApiError } from "../../utils/ApiError.js";
import { paginationOptions, paginationResult } from "../../utils/pagination.js";

const paymentSelect = {
  id: true,
  rentalId: true,
  amount: true,
  currency: true,
  paymentMethod: true,
  paymentStatus: true,
  paidAt: true,
  createdAt: true,
  rental: {
    select: {
      id: true,
      status: true,
      startTime: true,
      endTime: true,
      bicycle: {
        select: {
          id: true,
          bicycleCode: true,
        },
      },
    },
  },
};

const paymentAttemptSelect = {
  id: true,
  rentalId: true,
  amount: true,
  currency: true,
  paymentMethod: true,
  paymentStatus: true,
  stripePaymentIntentId: true,
  paidAt: true,
  createdAt: true,
};

const stripeMaximumAmount = 99_999_999n;
const supportedStripePaymentEvents = new Set([
  "payment_intent.succeeded",
  "payment_intent.payment_failed",
  "payment_intent.canceled",
  "payment_intent.processing",
]);

function currencyFractionDigits(currency) {
  try {
    return new Intl.NumberFormat("en", {
      style: "currency",
      currency: currency.toUpperCase(),
    }).resolvedOptions().maximumFractionDigits;
  } catch {
    throw new ApiError(
      500,
      "The configured payment currency is invalid",
      "PAYMENT_CURRENCY_INVALID",
    );
  }
}

function toStripeMinorUnits(amount, currency) {
  const amountParts = /^(\d+)(?:\.(\d+))?$/.exec(String(amount));
  if (!amountParts) {
    throw new ApiError(
      422,
      "The rental fee is not a valid payment amount",
      "INVALID_PAYMENT_AMOUNT",
    );
  }

  const fractionDigits = currencyFractionDigits(currency);
  const fraction = amountParts[2] || "";
  if (
    fraction.length > fractionDigits &&
    /[1-9]/.test(fraction.slice(fractionDigits))
  ) {
    throw new ApiError(
      422,
      "The rental fee cannot be represented in the configured currency",
      "INVALID_PAYMENT_AMOUNT",
    );
  }

  const scale = 10n ** BigInt(fractionDigits);
  const fractionalMinorUnits = fraction
    .slice(0, fractionDigits)
    .padEnd(fractionDigits, "0");
  const minorUnits =
    BigInt(amountParts[1]) * scale +
    BigInt(fractionalMinorUnits || "0");

  if (minorUnits <= 0n || minorUnits > stripeMaximumAmount) {
    throw new ApiError(
      422,
      "The rental fee is outside Stripe's supported amount range",
      "INVALID_PAYMENT_AMOUNT",
    );
  }

  return Number(minorUnits);
}

function toPayment(payment) {
  return {
    id: payment.id,
    rentalId: payment.rentalId,
    amount: Number(payment.amount),
    currency: payment.currency.trim().toLowerCase(),
    paymentMethod: payment.paymentMethod,
    paymentStatus: payment.paymentStatus,
    paidAt: payment.paidAt,
    createdAt: payment.createdAt,
    rental: payment.rental
      ? {
          id: payment.rental.id,
          status: payment.rental.status,
          startTime: payment.rental.startTime,
          endTime: payment.rental.endTime,
          bicycle: payment.rental.bicycle
            ? {
                id: payment.rental.bicycle.id,
                bicycleCode: payment.rental.bicycle.bicycleCode,
              }
            : null,
        }
      : undefined,
  };
}

function toPaymentStatus(payment) {
  return {
    paymentId: payment.id,
    rentalId: payment.rentalId,
    amount: Number(payment.amount),
    currency: payment.currency.trim().toLowerCase(),
    paymentMethod: payment.paymentMethod,
    paymentStatus: payment.paymentStatus,
    paidAt: payment.paidAt,
    createdAt: payment.createdAt,
  };
}

function assertPaymentIntentMatches(paymentIntent, payment, amount) {
  if (
    !paymentIntent ||
    typeof paymentIntent.id !== "string" ||
    !paymentIntent.id.startsWith("pi_") ||
    typeof paymentIntent.client_secret !== "string" ||
    paymentIntent.amount !== amount ||
    paymentIntent.currency?.toLowerCase() !==
      payment.currency.trim().toLowerCase() ||
    paymentIntent.metadata?.ebrs_payment_id !== payment.id ||
    paymentIntent.metadata?.ebrs_rental_id !== payment.rentalId
  ) {
    throw new ApiError(
      502,
      "Payment provider returned an invalid payment intent",
      "PAYMENT_PROVIDER_ERROR",
    );
  }
}

async function preparePaymentAttempt(rentalId, userId) {
  const currency = stripeClientSettings.currency.toLowerCase();

  for (let retry = 0; retry < 2; retry += 1) {
    try {
      return await prisma.$transaction(
        async (transaction) => {
          const rental = await transaction.rental.findUnique({
            where: { id: rentalId },
            select: {
              id: true,
              userId: true,
              status: true,
              totalFee: true,
            },
          });
          if (!rental) {
            throw new ApiError(404, "Rental not found", "NOT_FOUND");
          }
          if (rental.userId !== userId) {
            throw new ApiError(
              403,
              "You cannot pay for another customer's rental",
              "FORBIDDEN",
            );
          }
          if (rental.status !== "COMPLETED" || rental.totalFee == null) {
            throw new ApiError(
              409,
              "Payment is available only after a rental is completed",
              "RENTAL_NOT_COMPLETED",
            );
          }

          const rentalAmount = toStripeMinorUnits(rental.totalFee, currency);
          const successfulPayment = await transaction.payment.findFirst({
            where: { rentalId, paymentStatus: "PAID" },
            select: { id: true },
          });
          if (successfulPayment) {
            throw new ApiError(
              409,
              "This rental has already been paid",
              "RENTAL_ALREADY_PAID",
            );
          }

          const pendingPayment = await transaction.payment.findFirst({
            where: { rentalId, paymentStatus: "PENDING" },
            orderBy: { createdAt: "desc" },
            select: paymentAttemptSelect,
          });

          if (pendingPayment?.stripePaymentIntentId) {
            if (
              pendingPayment.paymentMethod !== "STRIPE" ||
              pendingPayment.currency.trim().toLowerCase() !== currency ||
              toStripeMinorUnits(
                pendingPayment.amount,
                pendingPayment.currency.trim(),
              ) !== rentalAmount
            ) {
              throw new ApiError(
                409,
                "The pending payment attempt does not match the completed rental",
                "PAYMENT_STATE_CONFLICT",
              );
            }
            return pendingPayment;
          }

          if (pendingPayment) {
            return transaction.payment.update({
              where: { id: pendingPayment.id },
              data: {
                amount: rental.totalFee,
                currency,
                paymentMethod: "STRIPE",
              },
              select: paymentAttemptSelect,
            });
          }

          return transaction.payment.create({
            data: {
              rentalId,
              amount: rental.totalFee,
              currency,
              paymentMethod: "STRIPE",
              paymentStatus: "PENDING",
            },
            select: paymentAttemptSelect,
          });
        },
        { isolationLevel: "Serializable" },
      );
    } catch (error) {
      if (error instanceof ApiError) {
        throw error;
      }
      if (error?.code === "P2034" || error?.code === "P2002") {
        if (retry === 0) {
          continue;
        }
        throw new ApiError(
          409,
          "Payment attempt changed; please retry",
          "PAYMENT_STATE_CONFLICT",
        );
      }
      throw error;
    }
  }

  throw new ApiError(
    409,
    "Payment attempt changed; please retry",
    "PAYMENT_STATE_CONFLICT",
  );
}

export async function createPaymentIntentForRental(rentalId, userId) {
  const payment = await preparePaymentAttempt(rentalId, userId);
  const currency = payment.currency.trim().toLowerCase();
  const amount = toStripeMinorUnits(payment.amount, currency);
  let paymentIntent;

  if (payment.stripePaymentIntentId) {
    paymentIntent = await retrieveStripePaymentIntent(
      payment.stripePaymentIntentId,
    );
  } else {
    paymentIntent = await createStripePaymentIntent(
      {
        amount,
        currency,
        automatic_payment_methods: { enabled: true },
        metadata: {
          ebrs_payment_id: payment.id,
          ebrs_rental_id: payment.rentalId,
        },
      },
      { idempotencyKey: `ebrs-payment-${payment.id}` },
    );
  }

  assertPaymentIntentMatches(paymentIntent, payment, amount);

  if (!payment.stripePaymentIntentId) {
    let updateResult;
    try {
      updateResult = await prisma.payment.updateMany({
        where: {
          id: payment.id,
          paymentStatus: "PENDING",
          stripePaymentIntentId: null,
        },
        data: { stripePaymentIntentId: paymentIntent.id },
      });
    } catch (error) {
      if (error?.code === "P2002") {
        throw new ApiError(
          409,
          "Payment attempt changed; please retry",
          "PAYMENT_STATE_CONFLICT",
        );
      }
      throw error;
    }

    if (updateResult.count !== 1) {
      const currentPayment = await prisma.payment.findUnique({
        where: { id: payment.id },
        select: {
          paymentStatus: true,
          stripePaymentIntentId: true,
        },
      });
      if (
        currentPayment?.paymentStatus !== "PENDING" ||
        currentPayment.stripePaymentIntentId !== paymentIntent.id
      ) {
        throw new ApiError(
          409,
          "Payment attempt changed; please retry",
          "PAYMENT_STATE_CONFLICT",
        );
      }
    }
  }

  return {
    paymentId: payment.id,
    clientSecret: paymentIntent.client_secret,
    publishableKey: stripeClientSettings.publishableKey,
    amount: Number(payment.amount),
    currency,
    status: payment.paymentStatus,
  };
}

export async function getRentalPaymentStatusForUser(
  rentalId,
  userId,
  userRole,
) {
  const rental = await prisma.rental.findUnique({
    where: { id: rentalId },
    select: { id: true, userId: true },
  });
  if (!rental) {
    throw new ApiError(404, "Rental not found", "NOT_FOUND");
  }
  if (userRole !== "ADMIN" && rental.userId !== userId) {
    throw new ApiError(
      403,
      "You cannot view another customer's payment",
      "FORBIDDEN",
    );
  }

  const payment = await prisma.payment.findFirst({
    where: { rentalId },
    orderBy: { createdAt: "desc" },
    select: paymentAttemptSelect,
  });
  if (!payment) {
    throw new ApiError(404, "Payment not found", "NOT_FOUND");
  }
  return toPaymentStatus(payment);
}

export async function getCustomerPaymentHistory(userId, query) {
  const where = {
    rental: {
      is: {
        userId,
      },
    },
    ...(query.paymentStatus
      ? { paymentStatus: query.paymentStatus }
      : {}),
  };
  const [payments, total] = await Promise.all([
    prisma.payment.findMany({
      where,
      ...paginationOptions(query),
      orderBy: { createdAt: "desc" },
      select: paymentSelect,
    }),
    prisma.payment.count({ where }),
  ]);
  return {
    payments: payments.map(toPayment),
    pagination: paginationResult(query.page, query.limit, total),
  };
}

export async function listAdminPayments(query) {
  const rentalFilter = {
    ...(query.rentalId ? { id: query.rentalId } : {}),
    ...(query.userId ? { userId: query.userId } : {}),
  };
  const where = {
    ...(query.paymentStatus
      ? { paymentStatus: query.paymentStatus }
      : {}),
    ...(Object.keys(rentalFilter).length > 0
      ? { rental: { is: rentalFilter } }
      : {}),
  };
  const [payments, total] = await Promise.all([
    prisma.payment.findMany({
      where,
      ...paginationOptions(query),
      orderBy: { createdAt: "desc" },
      select: paymentSelect,
    }),
    prisma.payment.count({ where }),
  ]);
  return {
    payments: payments.map(toPayment),
    pagination: paginationResult(query.page, query.limit, total),
  };
}

function isDuplicateStripeEventError(error) {
  const target = error?.meta?.target;
  return (
    error?.code === "P2002" &&
    (target === "stripeEventId" ||
      target?.includes?.("stripeEventId") ||
      JSON.stringify(target ?? "").includes("stripeEventId"))
  );
}

function paymentIntentEventDate(event) {
  return Number.isSafeInteger(event.created) && event.created > 0
    ? new Date(event.created * 1000)
    : new Date();
}

export async function processStripeWebhookEvent(event) {
  if (
    !event ||
    typeof event.id !== "string" ||
    !event.id.startsWith("evt_") ||
    typeof event.type !== "string"
  ) {
    throw new ApiError(
      400,
      "Invalid Stripe webhook event",
      "STRIPE_WEBHOOK_EVENT_INVALID",
    );
  }

  if (!supportedStripePaymentEvents.has(event.type)) {
    return { received: true };
  }

  const paymentIntentId = event.data?.object?.id;
  if (typeof paymentIntentId !== "string" || !paymentIntentId.startsWith("pi_")) {
    throw new ApiError(
      400,
      "Invalid Stripe PaymentIntent event",
      "STRIPE_WEBHOOK_EVENT_INVALID",
    );
  }

  try {
    await prisma.$transaction(
      async (transaction) => {
        const processedEvent =
          await transaction.stripeWebhookEvent.findUnique({
            where: { stripeEventId: event.id },
            select: { id: true },
          });
        if (processedEvent) {
          return;
        }

        const payment = await transaction.payment.findUnique({
          where: { stripePaymentIntentId: paymentIntentId },
          select: {
            id: true,
            rentalId: true,
            paymentStatus: true,
          },
        });
        if (!payment) {
          console.warn("Stripe webhook references an unknown PaymentIntent", {
            stripeEventId: event.id,
            paymentIntentId,
          });
          throw new ApiError(
            404,
            "PaymentIntent is not associated with a payment",
            "UNKNOWN_PAYMENT_INTENT",
          );
        }

        await transaction.stripeWebhookEvent.create({
          data: {
            stripeEventId: event.id,
            eventType: event.type,
          },
          select: { id: true },
        });

        if (event.type === "payment_intent.succeeded") {
          if (payment.paymentStatus === "PAID") {
            return;
          }

          const successfulPayment = await transaction.payment.findFirst({
            where: {
              rentalId: payment.rentalId,
              paymentStatus: "PAID",
              id: { not: payment.id },
            },
            select: { id: true },
          });
          if (successfulPayment) {
            console.error(
              "Stripe reported another successful payment for an already-paid rental",
              {
                stripeEventId: event.id,
                paymentId: payment.id,
                existingPaymentId: successfulPayment.id,
                rentalId: payment.rentalId,
              },
            );
            return;
          }

          await transaction.payment.updateMany({
            where: {
              id: payment.id,
              paymentStatus: { in: ["PENDING", "FAILED"] },
            },
            data: {
              paymentStatus: "PAID",
              paidAt: paymentIntentEventDate(event),
            },
          });
          return;
        }

        if (event.type === "payment_intent.payment_failed") {
          await transaction.payment.updateMany({
            where: {
              id: payment.id,
              paymentStatus: "PENDING",
            },
            data: { paymentStatus: "FAILED" },
          });
          return;
        }

        if (event.type === "payment_intent.canceled") {
          await transaction.payment.updateMany({
            where: {
              id: payment.id,
              paymentStatus: "PENDING",
            },
            data: { paymentStatus: "CANCELLED" },
          });
        }
      },
      { isolationLevel: "Serializable" },
    );
  } catch (error) {
    if (error instanceof ApiError) {
      throw error;
    }

    if (isDuplicateStripeEventError(error)) {
      return { received: true };
    }

    if (error?.code === "P2034") {
      try {
        const processedEvent = await prisma.stripeWebhookEvent.findUnique({
          where: { stripeEventId: event.id },
          select: { id: true },
        });
        if (processedEvent) {
          return { received: true };
        }
      } catch (lookupError) {
        console.error("Failed to check Stripe webhook idempotency", {
          stripeEventId: event.id,
          message: lookupError.message,
        });
      }
    }

    console.error("Failed to process Stripe webhook event", {
      stripeEventId: event.id,
      eventType: event.type,
      message: error.message,
    });
    throw new ApiError(
      503,
      "Unable to process Stripe webhook event",
      "STRIPE_WEBHOOK_PROCESSING_FAILED",
    );
  }

  return { received: true };
}
