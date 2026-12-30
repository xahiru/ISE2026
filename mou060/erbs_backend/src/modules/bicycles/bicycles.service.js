import { prisma } from "../../config/database.js";
import { ApiError } from "../../utils/ApiError.js";
import { paginationOptions, paginationResult } from "../../utils/pagination.js";
import { throwPrismaError } from "../../utils/prismaErrors.js";
import { createQrToken } from "../../utils/qrToken.js";

const bicycleSelect = {
  id: true,
  bicycleCode: true,
  bicycleType: true,
  batteryLevel: true,
  status: true,
  stationId: true,
  station: {
    select: {
      id: true,
      name: true,
    },
  },
  createdAt: true,
  updatedAt: true,
};

function toBicycle(bicycle) {
  return {
    id: bicycle.id,
    bicycleCode: bicycle.bicycleCode,
    bicycleType: bicycle.bicycleType,
    batteryLevel: bicycle.batteryLevel,
    status: bicycle.status,
    stationId: bicycle.stationId,
    station: bicycle.station
      ? {
          id: bicycle.station.id,
          name: bicycle.station.name,
        }
      : null,
    createdAt: bicycle.createdAt,
    updatedAt: bicycle.updatedAt,
  };
}

function buildBicycleWhere(query, availableOnly) {
  return {
    ...(availableOnly
      ? { status: "AVAILABLE" }
      : query.status
        ? { status: query.status }
        : { status: { not: "RETIRED" } }),
    ...(query.stationId ? { stationId: query.stationId } : {}),
    ...(query.minBattery !== undefined
      ? { batteryLevel: { gte: query.minBattery } }
      : {}),
    ...(query.search
      ? {
          bicycleCode: {
            contains: query.search,
            mode: "insensitive",
          },
        }
      : {}),
  };
}

async function findBicycle(id) {
  return prisma.bicycle.findUnique({
    where: { id },
    select: {
      ...bicycleSelect,
      status: true,
    },
  });
}

async function ensureStationExists(stationId) {
  const station = await prisma.station.findUnique({
    where: { id: stationId },
    select: { id: true },
  });
  if (!station) {
    throw new ApiError(404, "Station not found", "NOT_FOUND");
  }
}

export async function listBicycles(query, availableOnly = false) {
  const where = buildBicycleWhere(query, availableOnly);
  const [bicycles, total] = await Promise.all([
    prisma.bicycle.findMany({
      where,
      ...paginationOptions(query),
      orderBy: { bicycleCode: "asc" },
      select: bicycleSelect,
    }),
    prisma.bicycle.count({ where }),
  ]);

  return {
    bicycles: bicycles.map(toBicycle),
    pagination: paginationResult(query.page, query.limit, total),
  };
}

export async function getBicycle(id) {
  const bicycle = await findBicycle(id);
  if (!bicycle) {
    throw new ApiError(404, "Bicycle not found", "NOT_FOUND");
  }
  return toBicycle(bicycle);
}

export async function createBicycle(data) {
  await ensureStationExists(data.stationId);
  const { token, tokenHash } = createQrToken();
  let bicycle;

  try {
    bicycle = await prisma.bicycle.create({
      data: {
        ...data,
        status: data.status || "AVAILABLE",
        qrTokenHash: tokenHash,
      },
      select: bicycleSelect,
    });
  } catch (error) {
    throwPrismaError(error, {
      unique: "A bicycle with this code already exists",
      relation: "Station not found",
    });
  }

  return {
    bicycle: toBicycle(bicycle),
    qrToken: token,
  };
}

export async function updateBicycle(id, data) {
  const existing = await findBicycle(id);
  if (!existing) {
    throw new ApiError(404, "Bicycle not found", "NOT_FOUND");
  }
  if (existing.status === "RETIRED") {
    throw new ApiError(409, "Retired bicycles cannot be updated", "BICYCLE_RETIRED");
  }

  if (data.stationId) {
    await ensureStationExists(data.stationId);
  }
  const changesOperationalState =
    data.status !== undefined || data.stationId !== undefined;
  if (changesOperationalState) {
    const activeRentalCount = await prisma.rental.count({
      where: { bicycleId: id, status: "ACTIVE" },
    });
    if (
      existing.status === "RENTED" ||
      activeRentalCount > 0 ||
      (data.status !== undefined && data.status !== existing.status)
    ) {
      throw new ApiError(
        409,
        "Bicycle station or status cannot change while it has an active rental",
        "BICYCLE_HAS_ACTIVE_RENTAL",
      );
    }
  }

  try {
    const bicycle = await prisma.bicycle.update({
      where: { id },
      data,
      select: bicycleSelect,
    });
    return toBicycle(bicycle);
  } catch (error) {
    throwPrismaError(error, {
      unique: "A bicycle with this code already exists",
      notFound: "Bicycle not found",
      relation: "Station not found",
    });
  }
}

export async function retireBicycle(id) {
  const existing = await findBicycle(id);
  if (!existing) {
    throw new ApiError(404, "Bicycle not found", "NOT_FOUND");
  }
  if (existing.status === "RETIRED") {
    return toBicycle(existing);
  }

  const activeRentalCount = await prisma.rental.count({
    where: { bicycleId: id, status: "ACTIVE" },
  });
  if (existing.status === "RENTED" || activeRentalCount > 0) {
    throw new ApiError(
      409,
      "A bicycle with an active rental cannot be retired",
      "BICYCLE_HAS_ACTIVE_RENTAL",
    );
  }

  try {
    const bicycle = await prisma.bicycle.update({
      where: { id },
      data: { status: "RETIRED" },
      select: bicycleSelect,
    });
    return toBicycle(bicycle);
  } catch (error) {
    throwPrismaError(error, { notFound: "Bicycle not found" });
  }
}

export async function rotateBicycleQrToken(id) {
  const existing = await findBicycle(id);
  if (!existing) {
    throw new ApiError(404, "Bicycle not found", "NOT_FOUND");
  }
  if (existing.status === "RETIRED") {
    throw new ApiError(409, "Retired bicycles cannot receive a QR token", "BICYCLE_RETIRED");
  }

  const { token, tokenHash } = createQrToken();
  try {
    const bicycle = await prisma.bicycle.update({
      where: { id },
      data: { qrTokenHash: tokenHash },
      select: bicycleSelect,
    });
    return {
      bicycle: toBicycle(bicycle),
      qrToken: token,
    };
  } catch (error) {
    throwPrismaError(error, { notFound: "Bicycle not found" });
  }
}
