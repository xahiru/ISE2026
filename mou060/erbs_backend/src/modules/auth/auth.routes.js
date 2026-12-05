import express from "express";
import rateLimit from "express-rate-limit";
import { ApiError } from "../../utils/ApiError.js";
import { authenticate } from "../../middleware/auth.js";
import { validateRequest } from "../../middleware/validateRequest.js";
import { getCurrentUser, login, logout, register } from "./auth.controller.js";
import { loginSchema, registerSchema } from "./auth.schemas.js";

export function createAuthRouter() {
  const router = express.Router();
  const loginRateLimiter = rateLimit({
    windowMs: 15 * 60 * 1000,
    limit: 10,
    standardHeaders: true,
    legacyHeaders: false,
    handler(req, res, next) {
      next(new ApiError(429, "Too many login attempts. Please try again later.", "RATE_LIMITED"));
    },
  });

  router.post(
    "/register",
    validateRequest({ body: registerSchema }),
    register,
  );
  router.post(
    "/login",
    loginRateLimiter,
    validateRequest({ body: loginSchema }),
    login,
  );
  router.get("/me", authenticate, getCurrentUser);
  router.post("/logout", authenticate, logout);

  return router;
}
