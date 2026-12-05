import { createHash } from "node:crypto";
import { prisma } from "../../config/database.js";
import { ApiError } from "../../utils/ApiError.js";
import { paginationOptions, paginationResult } from "../../utils/pagination.js";

const rentalSelect = {
  id: true,
  userId: true,
  bicycleId: true,
  startTime: true,
  endTime: true,
  durationMinutes: true,
  totalFee: true,
  unlockFee: true,
  pricePerMinute: true,
  maximumDailyFee: true,
  status: true,
  createdAt: true,
  updatedAt: true,
  bicycle: {
    select: {
      id: true,
      bicycleCode: true,
      station: {
        select: {
          id: true,
          name: true,
        },
      },
    },
  },
  payments: {
    select: {
      id: true,
      amount: true,
      paymentMethod: true,
      paymentStatus: true,
      paidAt: true,
      createdAt: true,
    },
    orderBy: { createdAt: "desc" },
  },
};

const adminRentalSelect = {
  ...rentalSelect,
  user: {
    select: {
      id: true,
      name: true,
      email: true,
    },
  },
};

const pricingSelect = {
  unlockFee: true,
  pricePerMinute: true,
  maximumDailyFee: true,
};

function extractQrToken(qrCode) {
  const match = /^(?:ebrs:\/\/bicycle\/)?([A-Za-z0-9_-]{43}|[a-fA-F0-9]{64})$/.exec(
    qrCode,
  );
  if (!match) {
    throw new ApiError(
      400,
      "QR code must contain a supported opaque bicycle token",
      "INVALID_QR_CODE",
    );
  }
  return match[1];
}

function hashQrToken(token) {
  return createHash("sha256").update(token).digest("hex");
}

function toMoneyNumber(value) {
  return value == null ? null : Number(value);
}

function toPricing(pricing) {
  if (!pricing) {
    return null;
  }
  return {
    unlockFee: toMoneyNumber(pricing.unlockFee),
    pricePerMinute: toMoneyNumber(pricing.pricePerMinute),
    maximumDailyFee: toMoneyNumber(pricing.maximumDailyFee),
  };
}

function toPayment(payment) {
  return {
    id: payment.id,
    amount: toMoneyNumber(payment.amount),
    paymentMethod: payment.paymentMethod,
    paymentStatus: payment.paymentStatus,
    paidAt: payment.paidAt,
    createdAt: payment.createdAt,
  };
}

function toRental(rental, includeUser = false) {
  return {
    id: rental.id,
    ...(includeUser ? { user: rental.user } : {}),
    bicycle: rental.bicycle
      ? {
          id: rental.bicycle.id,
          bicycleCode: rental.bicycle.bicycleCode,
          station: rental.bicycle.station,
        }
      : { id: rental.bicycleId },
    startTime: rental.startTime,
    endTime: rental.endTime,
    durationMinutes: rental.durationMinutes,
    totalFee: toMoneyNumber(rental.totalFee),
    status: rental.status,
    payments: (rental.payments || []).map(toPayment),
    createdAt: rental.createdAt,
    updatedAt: rental.updatedAt,
  };
}

async function findBicycleForToken(qrCode) {
  const token = extractQrToken(qrCode);
  const bicycle = await prisma.bicycle.findUnique({
    where: { qrTokenHash: hashQrToken(token) },
    select: {
      id: true,
      bicycleCode: true,
      batteryLevel: true,
      status: true,
      station: {
        select: {
          id: true,
          name: true,
        },
      },
    },
  });

  if (!bicycle) {
    throw new ApiError(404, "QR code does not match a registered bicycle", "BICYCLE_NOT_FOUND");
  }
  return bicycle;
}

async function findActivePricing(client) {
  return client.pricing.findFirst({
    where: { isActive: true },
    orderBy: { createdAt: "desc" },
    select: pricingSelect,
  });
}

function parseDecimalToScaledInteger(value, scale) {
  const decimal = String(value);
  const match = /^(\d+)(?:\.(\d+))?$/.exec(decimal);
  if (!match) {
    throw new Error("Invalid non-negative decimal value in stored pricing");
  }
  const fraction = match[2] || "";
  if (fraction.length > scale && /[1-9]/.test(fraction.slice(scale))) {
    throw new Error("Stored pricing exceeds its supported decimal precision");
  }
  const scaledFraction = fraction.slice(0, scale).padEnd(scale, "0");
  return (
    BigInt(match[1]) * 10n ** BigInt(scale) +
    BigInt(scaledFraction || "0")
  );
}

export function calculateBillableMinutes(startTime, endTime) {
  const elapsedMilliseconds = endTime.getTime() - startTime.getTime();
  return Math.max(1, Math.ceil(elapsedMilliseconds / 60_000));
}

export function calculateRentalFeeCents({
  durationMinutes,
  unlockFee,
  pricePerMinute,
  maximumDailyFee,
}) {
  if (!Number.isSafeInteger(durationMinutes) || durationMinutes < 1) {
    throw new Error("Billable duration must be a positive safe integer");
  }

  const unlockFeeCents = parseDecimalToScaledInteger(unlockFee, 2);
  const rateTenThousandths = parseDecimalToScaledInteger(pricePerMinute, 4);
  const usageTenThousandths =
    BigInt(durationMinutes) * rateTenThousandths;

  let cappedUsageTenThousandths = usageTenThousandths;
  if (maximumDailyFee != null) {
    const dailyCapCents = parseDecimalToScaledInteger(maximumDailyFee, 2);
    const billedDays = Math.ceil(durationMinutes / 1440);
    const dailyCapTenThousandths =
      dailyCapCents * 100n * BigInt(billedDays);
    if (dailyCapTenThousandths < cappedUsageTenThousandths) {
      cappedUsageTenThousandths = dailyCapTenThousandths;
    }
  }

  const roundedUsageCents = (cappedUsageTenThousandths + 50n) / 100n;
  const totalFeeCents = unlockFeeCents + roundedUsageCents;
  if (totalFeeCents > 9_999_999_999n) {
    throw new ApiError(
      409,
      "Calculated rental fee exceeds the supported amount",
      "MAXIMUM_RENTAL_FEE_EXCEEDED",
    );
  }
  return Number(totalFeeCents);
}

function centsToDecimal(cents) {
  return `${Math.floor(cents / 100)}.${String(cents % 100).padStart(2, "0")}`;
}

export async function scanBicycle(qrCode, userId) {
  const bicycle = await findBicycleForToken(qrCode);
  const [activeRental, pricing] = await Promise.all([
    prisma.rental.findFirst({
      where: { userId, status: "ACTIVE" },
      select: { id: true },
    }),
    findActivePricing(prisma),
  ]);
  const available = bicycle.status === "AVAILABLE";
  const canStartRental = available && !activeRental && Boolean(pricing);
  const reason = !available
    ? "BICYCLE_UNAVAILABLE"
    : activeRental
      ? "ACTIVE_RENTAL_EXISTS"
      : !pricing
        ? "PRICING_UNAVAILABLE"
        : undefined;

  return {
    bicycleId: bicycle.id,
    bicycleCode: bicycle.bicycleCode,
    batteryLevel: bicycle.batteryLevel,
    status: bicycle.status,
    station: bicycle.station,
    pricing: toPricing(pricing),
    canStartRental,
    ...(reason ? { reason } : {}),
  };
}

export async function startRental(qrCode, userId) {
  const bicycle = await findBicycleForToken(qrCode);

  try {
    const rental = await prisma.$transaction(
      async (transaction) => {
        const claimedBicycle = await transaction.bicycle.updateMany({
          where: {
            id: bicycle.id,
            status: "AVAILABLE",
          },
          data: { status: "RENTED" },
        });
        if (claimedBicycle.count !== 1) {
          throw new ApiError(
            409,
            "Bicycle is no longer available",
            "BICYCLE_UNAVAILABLE",
          );
        }

        const activeRental = await transaction.rental.findFirst({
          where: { userId, status: "ACTIVE" },
          select: { id: true },
        });
        if (activeRental) {
          throw new ApiError(
            409,
            "You already have an active rental",
            "ACTIVE_RENTAL_EXISTS",
          );
        }

        const pricing = await findActivePricing(transaction);
        if (!pricing) {
          throw new ApiError(
            409,
            "Rental pricing is not configured",
            "PRICING_UNAVAILABLE",
          );
        }

        return transaction.rental.create({
          data: {
            userId,
            bicycleId: bicycle.id,
            startTime: new Date(),
            unlockFee: pricing.unlockFee,
            pricePerMinute: pricing.pricePerMinute,
            maximumDailyFee: pricing.maximumDailyFee,
            status: "ACTIVE",
          },
          select: {
            id: true,
            startTime: true,
            status: true,
            bicycle: {
              select: {
                id: true,
                bicycleCode: true,
              },
            },
          },
        });
      },
      { isolationLevel: "Serializable" },
    );

    return {
      id: rental.id,
      bicycle: rental.bicycle,
      startTime: rental.startTime,
      status: rental.status,
    };
  } catch (error) {
    if (error instanceof ApiError) {
      throw error;
    }
    if (error?.code === "P2002" || error?.code === "P2034") {
      throw new ApiError(
        409,
        "An active rental already exists or the bicycle is no longer available",
        "ACTIVE_RENTAL_CONFLICT",
      );
    }
    throw error;
  }
}

export async function getActiveRental(userId) {
  const rental = await prisma.rental.findFirst({
    where: { userId, status: "ACTIVE" },
    orderBy: { startTime: "desc" },
    select: rentalSelect,
  });
  return rental ? toRental(rental) : null;
}

export async function getRentalHistory(userId, query) {
  const where = {
    userId,
    ...(query.status ? { status: query.status } : {}),
  };
  const [rentals, total] = await Promise.all([
    prisma.rental.findMany({
      where,
      ...paginationOptions(query),
      orderBy: { startTime: "desc" },
      select: rentalSelect,
    }),
    prisma.rental.count({ where }),
  ]);
  return {
    rentals: rentals.map((rental) => toRental(rental)),
    pagination: paginationResult(query.page, query.limit, total),
  };
}

export async function endRental(rentalId, userId) {
  try {
    return await prisma.$transaction(
      async (transaction) => {
        const currentRental = await transaction.rental.findUnique({
          where: { id: rentalId },
          select: {
            id: true,
            userId: true,
            bicycleId: true,
            startTime: true,
            unlockFee: true,
            pricePerMinute: true,
            maximumDailyFee: true,
            status: true,
            bicycle: {
              select: {
                id: true,
                bicycleCode: true,
              },
            },
          },
        });

        if (!currentRental) {
          throw new ApiError(404, "Rental not found", "NOT_FOUND");
        }
        if (currentRental.userId !== userId) {
          throw new ApiError(
            403,
            "You cannot end another user's rental",
            "FORBIDDEN",
          );
        }
        if (currentRental.status !== "ACTIVE") {
          throw new ApiError(409, "Rental is not active", "RENTAL_NOT_ACTIVE");
        }

        const endTime = new Date();
        const durationMinutes = calculateBillableMinutes(
          currentRental.startTime,
          endTime,
        );
        const totalFeeCents = calculateRentalFeeCents({
          durationMinutes,
          unlockFee: currentRental.unlockFee,
          pricePerMinute: currentRental.pricePerMinute,
          maximumDailyFee: currentRental.maximumDailyFee,
        });
        const totalFee = centsToDecimal(totalFeeCents);
        const updateResult = await transaction.rental.updateMany({
          where: {
            id: rentalId,
            userId,
            status: "ACTIVE",
          },
          data: {
            status: "COMPLETED",
            endTime,
            durationMinutes,
            totalFee,
          },
        });
        if (updateResult.count !== 1) {
          throw new ApiError(
            409,
            "Rental is no longer active",
            "RENTAL_NOT_ACTIVE",
          );
        }

        const bicycleResult = await transaction.bicycle.updateMany({
          where: {
            id: currentRental.bicycleId,
            status: "RENTED",
          },
          data: { status: "AVAILABLE" },
        });
        if (bicycleResult.count !== 1) {
          throw new ApiError(
            409,
            "Bicycle state changed while completing the rental",
            "BICYCLE_STATE_CONFLICT",
          );
        }

        const payment = await transaction.payment.create({
          data: {
            rentalId,
            amount: totalFee,
            paymentStatus: "PENDING",
          },
          select: {
            id: true,
            amount: true,
            paymentMethod: true,
            paymentStatus: true,
            paidAt: true,
            createdAt: true,
          },
        });

        return {
          rental: {
            id: currentRental.id,
            bicycle: currentRental.bicycle,
            startTime: currentRental.startTime,
            endTime,
            durationMinutes,
            totalFee: totalFeeCents / 100,
            status: "COMPLETED",
          },
          payment: toPayment(payment),
        };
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
        "Rental state changed while completing the rental",
        "RENTAL_STATE_CONFLICT",
      );
    }
    throw error;
  }
}

export async function listAdminRentals(query) {
  const where = {
    ...(query.status ? { status: query.status } : {}),
    ...(query.userId ? { userId: query.userId } : {}),
    ...(query.bicycleId ? { bicycleId: query.bicycleId } : {}),
  };
  const [rentals, total] = await Promise.all([
    prisma.rental.findMany({
      where,
      ...paginationOptions(query),
      orderBy: { startTime: "desc" },
      select: adminRentalSelect,
    }),
    prisma.rental.count({ where }),
  ]);
  return {
    rentals: rentals.map((rental) => toRental(rental, true)),
    pagination: paginationResult(query.page, query.limit, total),
  };
}

export async function getAdminRental(rentalId) {
  const rental = await prisma.rental.findUnique({
    where: { id: rentalId },
    select: adminRentalSelect,
  });
  if (!rental) {
    throw new ApiError(404, "Rental not found", "NOT_FOUND");
  }
  return toRental(rental, true);
}
