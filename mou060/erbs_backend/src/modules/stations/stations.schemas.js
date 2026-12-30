import { z } from "zod";
import { paginationSchema } from "../../utils/pagination.js";

export const stationIdParamsSchema = z.object({
  id: z.string().uuid(),
});

export const stationsQuerySchema = paginationSchema.extend({
  name: z.string().trim().min(1).max(120).optional(),
});

const stationFields = {
  name: z.string().trim().min(1).max(120),
  address: z.string().trim().min(1).max(500),
  latitude: z.number().min(-90).max(90).nullable(),
  longitude: z.number().min(-180).max(180).nullable(),
};

export const createStationSchema = z.object({
  name: stationFields.name,
  address: stationFields.address,
  latitude: stationFields.latitude.optional(),
  longitude: stationFields.longitude.optional(),
}).strict();

export const updateStationSchema = z
  .object({
    name: stationFields.name.optional(),
    address: stationFields.address.optional(),
    latitude: stationFields.latitude.optional(),
    longitude: stationFields.longitude.optional(),
  })
  .strict()
  .refine((value) => Object.keys(value).length > 0, {
    message: "At least one station field must be provided",
  });
