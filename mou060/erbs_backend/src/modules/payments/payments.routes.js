import express from "express";
import { authenticate, authorize } from "../../middleware/auth.js";
import { validateRequest } from "../../middleware/validateRequest.js";
import {
  createPaymentIntent,
  getAdminPaymentHistory,
  getPaymentHistory,
  getRentalPaymentStatus,
} from "./payments.controller.js";
import {
  adminPaymentsQuerySchema,
  paymentHistoryQuerySchema,
  paymentIntentRequestSchema,
  paymentRentalIdParamsSchema,
} from "./payments.schemas.js";

export function createPaymentsRouter() {
  const router = express.Router();

  router.get(
    "/:rentalId/status",
    authenticate,
    validateRequest({ params: paymentRentalIdParamsSchema }),
    getRentalPaymentStatus,
  );

  router.use(authenticate, authorize("CUSTOMER"));
  router.post(
    "/:rentalId/intent",
    validateRequest({
      params: paymentRentalIdParamsSchema,
      body: paymentIntentRequestSchema,
    }),
    createPaymentIntent,
  );
  router.get(
    "/history",
    validateRequest({ query: paymentHistoryQuerySchema }),
    getPaymentHistory,
  );
  return router;
}

export function createAdminPaymentsRouter() {
  const router = express.Router();
  router.use(authenticate, authorize("ADMIN"));
  router.get(
    "/",
    validateRequest({ query: adminPaymentsQuerySchema }),
    getAdminPaymentHistory,
  );
  return router;
}
