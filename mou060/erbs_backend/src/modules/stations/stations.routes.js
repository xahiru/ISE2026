import express from "express";
import { authenticate, authorize } from "../../middleware/auth.js";
import { validateRequest } from "../../middleware/validateRequest.js";
import {
  createStationRecord,
  deleteStationRecord,
  getStationById,
  getStations,
  updateStationRecord,
} from "./stations.controller.js";
import {
  createStationSchema,
  stationIdParamsSchema,
  stationsQuerySchema,
  updateStationSchema,
} from "./stations.schemas.js";

export function createStationsRouter() {
  const router = express.Router();
  router.use(authenticate);
  router.get("/", validateRequest({ query: stationsQuerySchema }), getStations);
  router.get(
    "/:id",
    validateRequest({ params: stationIdParamsSchema }),
    getStationById,
  );
  return router;
}

export function createAdminStationsRouter() {
  const router = express.Router();
  router.use(authenticate, authorize("ADMIN"));
  router.post(
    "/",
    validateRequest({ body: createStationSchema }),
    createStationRecord,
  );
  router.patch(
    "/:id",
    validateRequest({
      params: stationIdParamsSchema,
      body: updateStationSchema,
    }),
    updateStationRecord,
  );
  router.delete(
    "/:id",
    validateRequest({ params: stationIdParamsSchema }),
    deleteStationRecord,
  );
  return router;
}
