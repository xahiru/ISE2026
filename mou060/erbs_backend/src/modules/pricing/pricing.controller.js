import { successResponse } from "../../utils/ApiResponse.js";
import {
  getActivePricing,
  replaceActivePricing,
} from "./pricing.service.js";

export async function getCurrentPricing(req, res) {
  const pricing = await getActivePricing();
  return successResponse(res, 200, "Current pricing", { pricing });
}

export async function updateCurrentPricing(req, res) {
  const pricing = await replaceActivePricing(req.validated.body);
  return successResponse(res, 200, "Pricing updated", { pricing });
}
