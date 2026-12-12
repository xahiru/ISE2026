import { successResponse } from "../../utils/ApiResponse.js";
import {
  createBicycle,
  getBicycle,
  listBicycles,
  retireBicycle,
  rotateBicycleQrToken,
  updateBicycle,
} from "./bicycles.service.js";

export async function getBicycles(req, res) {
  const result = await listBicycles(req.validated.query);
  return successResponse(res, 200, "Bicycles", result);
}

export async function getAvailableBicycles(req, res) {
  const result = await listBicycles(req.validated.query, true);
  return successResponse(res, 200, "Available bicycles", result);
}

export async function getBicycleById(req, res) {
  const bicycle = await getBicycle(req.validated.params.id);
  return successResponse(res, 200, "Bicycle details", { bicycle });
}

export async function createBicycleRecord(req, res) {
  const result = await createBicycle(req.validated.body);
  return successResponse(res, 201, "Bicycle created", result);
}

export async function updateBicycleRecord(req, res) {
  const bicycle = await updateBicycle(
    req.validated.params.id,
    req.validated.body,
  );
  return successResponse(res, 200, "Bicycle updated", { bicycle });
}

export async function retireBicycleRecord(req, res) {
  const bicycle = await retireBicycle(req.validated.params.id);
  return successResponse(res, 200, "Bicycle retired", { bicycle });
}

export async function rotateBicycleToken(req, res) {
  const result = await rotateBicycleQrToken(req.validated.params.id);
  return successResponse(res, 200, "Bicycle QR token rotated", result);
}
