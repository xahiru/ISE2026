import { prisma } from "../../config/database.js";
import { ApiError } from "../../utils/ApiError.js";
import { paginationOptions, paginationResult } from "../../utils/pagination.js";
import { throwPrismaError } from "../../utils/prismaErrors.js";

const stationSelect = {
  id: true,
  name: true,
  address: true,
  latitude: true,
  longitude: true,
  createdAt: true,
  updatedAt: true,
};

function toStation(station) {
  return {
    id: station.id,
    name: station.name,
    address: station.address,
    latitude: station.latitude == null ? null : Number(station.latitude),
    longitude: station.longitude == null ? null : Number(station.longitude),
    createdAt: station.createdAt,
    updatedAt: station.updatedAt,
  };
}

export async function listStations(query) {
  const where = query.name
    ? { name: { contains: query.name, mode: "insensitive" } }
    : {};
  const [stations, total] = await Promise.all([
    prisma.station.findMany({
      where,
      ...paginationOptions(query),
      orderBy: { name: "asc" },
      select: stationSelect,
    }),
    prisma.station.count({ where }),
  ]);

  return {
    stations: stations.map(toStation),
    pagination: paginationResult(query.page, query.limit, total),
  };
}

export async function getStation(id) {
  const station = await prisma.station.findUnique({
    where: { id },
    select: stationSelect,
  });
  if (!station) {
    throw new ApiError(404, "Station not found", "NOT_FOUND");
  }
  return toStation(station);
}

export async function createStation(data) {
  const station = await prisma.station.create({
    data,
    select: stationSelect,
  });
  return toStation(station);
}

export async function updateStation(id, data) {
  try {
    const station = await prisma.station.update({
      where: { id },
      data,
      select: stationSelect,
    });
    return toStation(station);
  } catch (error) {
    throwPrismaError(error, { notFound: "Station not found" });
  }
}

export async function deleteStation(id) {
  const station = await prisma.station.findUnique({
    where: { id },
    select: { id: true },
  });
  if (!station) {
    throw new ApiError(404, "Station not found", "NOT_FOUND");
  }

  const bicycleCount = await prisma.bicycle.count({ where: { stationId: id } });
  if (bicycleCount > 0) {
    throw new ApiError(
      409,
      "Station cannot be deleted while bicycles are assigned to it",
      "STATION_HAS_BICYCLES",
    );
  }

  try {
    const deletedStation = await prisma.station.delete({
      where: { id },
      select: stationSelect,
    });
    return toStation(deletedStation);
  } catch (error) {
    throwPrismaError(error, {
      notFound: "Station not found",
      relation: "Station cannot be deleted while related records exist",
    });
  }
}
