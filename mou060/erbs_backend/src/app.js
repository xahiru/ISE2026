import express from "express";
import cors from "cors";
import helmet from "helmet";
import { env } from "./config/env.js";
import { successResponse } from "./utils/ApiResponse.js";
import { errorHandler, notFoundHandler } from "./middleware/errorHandler.js";
import { createAuthRouter } from "./modules/auth/auth.routes.js";
import {
  createAdminUsersRouter,
  createUsersRouter,
} from "./modules/users/users.routes.js";
import {
  createAdminStationsRouter,
  createStationsRouter,
} from "./modules/stations/stations.routes.js";
import {
  createAdminBicyclesRouter,
  createBicyclesRouter,
} from "./modules/bicycles/bicycles.routes.js";
import {
  createAdminRentalsRouter,
  createRentalsRouter,
} from "./modules/rentals/rentals.routes.js";
import {
  createAdminPricingRouter,
  createPricingRouter,
} from "./modules/pricing/pricing.routes.js";
import {
  createAdminPaymentsRouter,
  createPaymentsRouter,
} from "./modules/payments/payments.routes.js";
import { handleStripeWebhook } from "./modules/payments/payments.controller.js";
import { createAdminDashboardRouter } from "./modules/dashboard/dashboard.routes.js";

export function createApp() {
  const app = express();

  app.disable("x-powered-by");
  app.use(helmet());
  app.use(
    cors({
      origin(origin, callback) {
        if (!origin || env.CLIENT_ORIGINS.includes(origin)) {
          callback(null, true);
          return;
        }
        callback(null, false);
      },
    }),
  );
  app.post(
    "/api/v1/webhooks/stripe",
    express.raw({ type: "application/json", limit: "100kb" }),
    handleStripeWebhook,
  );
  app.use(express.json({ limit: "100kb" }));

  app.get("/api/v1/health", (req, res) => {
    successResponse(res, 200, "EBRS API is healthy", {
      status: "ok",
    });
  });

  app.use("/api/v1/auth", createAuthRouter());
  app.use("/api/v1/users", createUsersRouter());
  app.use("/api/v1/admin/users", createAdminUsersRouter());
  app.use("/api/v1/stations", createStationsRouter());
  app.use("/api/v1/admin/stations", createAdminStationsRouter());
  app.use("/api/v1/bicycles", createBicyclesRouter());
  app.use("/api/v1/admin/bicycles", createAdminBicyclesRouter());
  app.use("/api/v1/rentals", createRentalsRouter());
  app.use("/api/v1/admin/rentals", createAdminRentalsRouter());
  app.use("/api/v1/pricing", createPricingRouter());
  app.use("/api/v1/admin/pricing", createAdminPricingRouter());
  app.use("/api/v1/payments", createPaymentsRouter());
  app.use("/api/v1/admin/payments", createAdminPaymentsRouter());
  app.use("/api/v1/admin/dashboard", createAdminDashboardRouter());
  app.use(notFoundHandler);
  app.use(errorHandler);

  return app;
}
