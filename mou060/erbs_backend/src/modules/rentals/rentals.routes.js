import express from "express";
import { authenticate, authorize } from "../../middleware/auth.js";
import { validateRequest } from "../../middleware/validateRequest.js";
import {
  endCustomerRental,
  getAdminRentalById,
  getAdminRentals,
  getCustomerActiveRental,
  getCustomerRentalHistory,
  scanQrCode,
  startRentalForCustomer,
} from "./rentals.controller.js";
import {
  adminRentalsQuerySchema,
  rentalHistoryQuerySchema,
  rentalIdParamsSchema,
  scanRentalSchema,
  startRentalSchema,
} from "./rentals.schemas.js";

export function createRentalsRouter() {
  const router = express.Router();
  router.use(authenticate, authorize("CUSTOMER"));
  router.post(
    "/scan",
    validateRequest({ body: scanRentalSchema }),
    scanQrCode,
  );
  router.post(
    "/start",
    validateRequest({ body: startRentalSchema }),
    startRentalForCustomer,
  );
  router.get("/active", getCustomerActiveRental);
  router.get(
    "/history",
    validateRequest({ query: rentalHistoryQuerySchema }),
    getCustomerRentalHistory,
  );
  router.post(
    "/:id/end",
    validateRequest({ params: rentalIdParamsSchema }),
    endCustomerRental,
  );
  return router;
}

export function createAdminRentalsRouter() {
  const router = express.Router();
  router.use(authenticate, authorize("ADMIN"));
  router.get(
    "/",
    validateRequest({ query: adminRentalsQuerySchema }),
    getAdminRentals,
  );
  router.get(
    "/:id",
    validateRequest({ params: rentalIdParamsSchema }),
    getAdminRentalById,
  );
  return router;
}
