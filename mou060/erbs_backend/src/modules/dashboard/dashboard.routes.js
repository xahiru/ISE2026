import express from "express";
import { authenticate, authorize } from "../../middleware/auth.js";
import { getDashboardStatistics } from "./dashboard.controller.js";

export function createAdminDashboardRouter() {
  const router = express.Router();
  router.use(authenticate, authorize("ADMIN"));
  router.get("/stats", getDashboardStatistics);
  return router;
}
