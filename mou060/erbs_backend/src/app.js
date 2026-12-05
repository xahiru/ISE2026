import express from "express";
import cors from "cors";
import helmet from "helmet";
import { env } from "./config/env.js";
import { successResponse } from "./utils/ApiResponse.js";
import { errorHandler, notFoundHandler } from "./middleware/errorHandler.js";
import { createAuthRouter } from "./modules/auth/auth.routes.js";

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
  app.use(express.json({ limit: "100kb" }));

  app.get("/api/v1/health", (req, res) => {
    successResponse(res, 200, "EBRS API is healthy", {
      status: "ok",
    });
  });

  app.use("/api/v1/auth", createAuthRouter());
  app.use(notFoundHandler);
  app.use(errorHandler);

  return app;
}
