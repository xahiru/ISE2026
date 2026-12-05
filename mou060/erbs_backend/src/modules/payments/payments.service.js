import { env } from "../../config/env.js";
import { prisma } from "../../config/database.js";
import { ApiError } from "../../utils/ApiError.js";
import { paginationOptions, paginationResult } from "../../utils/pagination.js";

const paymentSelect = {
  id: true,
  rentalId: true,
  amount: true,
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

function toPayment(payment) {
  return {
    id: payment.id,
    amount: Number(payment.amount),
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

function toPaymentAttempt(payment) {
  return {
    id: payment.id,
    amount: Number(payment.amount),
    paymentMethod: payment.paymentMethod,
    paymentStatus: payment.paymentStatus,
    paidAt: payment.paidAt,
    createdAt: payment.createdAt,
  };
}

export async function payForRental(rentalId, userId, simulateFailure) {
  if (simulateFailure && env.NODE_ENV === "production") {
    throw new ApiError(
      400,
      "Simulated failures are disabled in production",
      "SIMULATION_OPTION_DISABLED",
    );
  }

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

        const previousAttempt = await transaction.payment.findFirst({
          where: { rentalId },
          orderBy: { createdAt: "desc" },
          select: {
            id: true,
            amount: true,
            paymentStatus: true,
          },
        });
        if (previousAttempt?.paymentStatus === "PAID") {
          throw new ApiError(
            409,
            "This rental has already been paid",
            "RENTAL_ALREADY_PAID",
          );
        }

        const paymentStatus = simulateFailure ? "FAILED" : "PAID";
        const paidAt = paymentStatus === "PAID" ? new Date() : null;

        if (previousAttempt?.paymentStatus === "PENDING") {
          const updated = await transaction.payment.updateMany({
            where: {
              id: previousAttempt.id,
              paymentStatus: "PENDING",
            },
            data: {
              paymentStatus,
              paidAt,
            },
          });
          if (updated.count !== 1) {
            throw new ApiError(
              409,
              "Payment attempt changed; please retry",
              "PAYMENT_STATE_CONFLICT",
            );
          }

          const payment = await transaction.payment.findUnique({
            where: { id: previousAttempt.id },
            select: paymentSelect,
          });
          return toPaymentAttempt(payment);
        }

        const payment = await transaction.payment.create({
          data: {
            rentalId,
            amount: rental.totalFee,
            paymentMethod: "SIMULATED",
            paymentStatus,
            paidAt,
          },
          select: paymentSelect,
        });
        return toPaymentAttempt(payment);
      },
      { isolationLevel: "Serializable" },
    );
  } catch (error) {
    if (error instanceof ApiError) {
      throw error;
    }
    if (error?.code === "P2034") {
      throw new ApiError(
        409,
        "Payment attempt changed; please retry",
        "PAYMENT_STATE_CONFLICT",
      );
    }
    throw error;
  }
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
