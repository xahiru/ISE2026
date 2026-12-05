import { prisma } from "../../config/database.js";
import { ApiError } from "../../utils/ApiError.js";

function toPricing(pricing) {
  return {
    id: pricing.id,
    unlockFee: Number(pricing.unlockFee),
    pricePerMinute: Number(pricing.pricePerMinute),
    maximumDailyFee:
      pricing.maximumDailyFee == null
        ? null
        : Number(pricing.maximumDailyFee),
    createdAt: pricing.createdAt,
    updatedAt: pricing.updatedAt,
  };
}

export async function getActivePricing() {
  const pricing = await prisma.pricing.findFirst({
    where: { isActive: true },
    orderBy: { createdAt: "desc" },
    select: {
      id: true,
      unlockFee: true,
      pricePerMinute: true,
      maximumDailyFee: true,
      createdAt: true,
      updatedAt: true,
    },
  });

  if (!pricing) {
    throw new ApiError(404, "Active pricing is not configured", "PRICING_NOT_FOUND");
  }
  return toPricing(pricing);
}

export async function replaceActivePricing(data) {
  try {
    const pricing = await prisma.$transaction(
      async (transaction) => {
        const activePricing = await transaction.pricing.findFirst({
          where: { isActive: true },
          select: { id: true },
        });

        if (activePricing) {
          const retired = await transaction.pricing.updateMany({
            where: {
              id: activePricing.id,
              isActive: true,
            },
            data: { isActive: false },
          });
          if (retired.count !== 1) {
            throw new ApiError(
              409,
              "Active pricing changed while it was being updated",
              "PRICING_STATE_CONFLICT",
            );
          }
        }

        return transaction.pricing.create({
          data: {
            ...data,
            isActive: true,
          },
          select: {
            id: true,
            unlockFee: true,
            pricePerMinute: true,
            maximumDailyFee: true,
            createdAt: true,
            updatedAt: true,
          },
        });
      },
      { isolationLevel: "Serializable" },
    );
    return toPricing(pricing);
  } catch (error) {
    if (error instanceof ApiError) {
      throw error;
    }
    if (error?.code === "P2002" || error?.code === "P2034") {
      throw new ApiError(
        409,
        "Pricing changed concurrently; please retry",
        "PRICING_STATE_CONFLICT",
      );
    }
    throw error;
  }
}
