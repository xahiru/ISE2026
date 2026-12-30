import express from "express";
import { authenticate, authorize } from "../../middleware/auth.js";
import { validateRequest } from "../../middleware/validateRequest.js";
import {
  getCurrentPricing,
  updateCurrentPricing,
} from "./pricing.controller.js";
import { updatePricingSchema } from "./pricing.schemas.js";

export function createPricingRouter() {
  const router = express.Router();
  router.get("/", authenticate, getCurrentPricing);
  return router;
}

export function createAdminPricingRouter() {
  const router = express.Router();
  router.patch(
    "/",
    authenticate,
    authorize("ADMIN"),
    validateRequest({ body: updatePricingSchema }),
    updateCurrentPricing,
  );
  return router;
}
