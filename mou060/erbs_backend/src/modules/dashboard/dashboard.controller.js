import { successResponse } from "../../utils/ApiResponse.js";
import { getDashboardStats } from "./dashboard.service.js";

export async function getDashboardStatistics(req, res) {
  const stats = await getDashboardStats();
  successResponse(res, 200, "Dashboard statistics retrieved successfully", {
    stats,
  });
}
