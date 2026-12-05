import express from "express";
import { authenticate, authorize } from "../../middleware/auth.js";
import { validateRequest } from "../../middleware/validateRequest.js";
import {
  getAdminPaymentHistory,
  getPaymentHistory,
  payRental,
} from "./payments.controller.js";
import {
  adminPaymentsQuerySchema,
  paymentHistoryQuerySchema,
  paymentRentalIdParamsSchema,
  paymentRequestSchema,
} from "./payments.schemas.js";

export function createPaymentsRouter() {
  const router = express.Router();
  router.use(authenticate, authorize("CUSTOMER"));
  router.post(
    "/:rentalId/pay",
    validateRequest({
      params: paymentRentalIdParamsSchema,
      body: paymentRequestSchema,
    }),
    payRental,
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
