import { successResponse } from "../../utils/ApiResponse.js";
import {
  createStation,
  deleteStation,
  getStation,
  listStations,
  updateStation,
} from "./stations.service.js";

export async function getStations(req, res) {
  const result = await listStations(req.validated.query);
  return successResponse(res, 200, "Stations", result);
}

export async function getStationById(req, res) {
  const station = await getStation(req.validated.params.id);
  return successResponse(res, 200, "Station details", { station });
}

export async function createStationRecord(req, res) {
  const station = await createStation(req.validated.body);
  return successResponse(res, 201, "Station created", { station });
}

export async function updateStationRecord(req, res) {
  const station = await updateStation(
    req.validated.params.id,
    req.validated.body,
  );
  return successResponse(res, 200, "Station updated", { station });
}

export async function deleteStationRecord(req, res) {
  const station = await deleteStation(req.validated.params.id);
  return successResponse(res, 200, "Station deleted", { station });
}
