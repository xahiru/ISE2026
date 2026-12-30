import express from "express";
import { authenticate, authorize } from "../../middleware/auth.js";
import { validateRequest } from "../../middleware/validateRequest.js";
import {
  createBicycleRecord,
  getAvailableBicycles,
  getBicycleById,
  getBicycles,
  retireBicycleRecord,
  rotateBicycleToken,
  updateBicycleRecord,
} from "./bicycles.controller.js";
import {
  availableBicyclesQuerySchema,
  bicyclesQuerySchema,
  bicycleIdParamsSchema,
  createBicycleSchema,
  updateBicycleSchema,
} from "./bicycles.schemas.js";

export function createBicyclesRouter() {
  const router = express.Router();
  router.use(authenticate);
  router.get("/", validateRequest({ query: bicyclesQuerySchema }), getBicycles);
  router.get(
    "/available",
    validateRequest({ query: availableBicyclesQuerySchema }),
    getAvailableBicycles,
  );
  router.get(
    "/:id",
    validateRequest({ params: bicycleIdParamsSchema }),
    getBicycleById,
  );
  return router;
}

export function createAdminBicyclesRouter() {
  const router = express.Router();
  router.use(authenticate, authorize("ADMIN"));
  router.post(
    "/",
    validateRequest({ body: createBicycleSchema }),
    createBicycleRecord,
  );
  router.post(
    "/:id/qr-token",
    validateRequest({ params: bicycleIdParamsSchema }),
    rotateBicycleToken,
  );
  router.patch(
    "/:id",
    validateRequest({
      params: bicycleIdParamsSchema,
      body: updateBicycleSchema,
    }),
    updateBicycleRecord,
  );
  router.delete(
    "/:id",
    validateRequest({ params: bicycleIdParamsSchema }),
    retireBicycleRecord,
  );
  return router;
}
