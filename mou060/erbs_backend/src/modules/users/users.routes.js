import express from "express";
import { authenticate, authorize } from "../../middleware/auth.js";
import { validateRequest } from "../../middleware/validateRequest.js";
import {
  getOwnProfile,
  getUser,
  getUsers,
  updateOwnProfile,
  updateUser,
} from "./users.controller.js";
import {
  adminUsersQuerySchema,
  updateUserProfileSchema,
  userIdParamsSchema,
} from "./users.schemas.js";

export function createUsersRouter() {
  const router = express.Router();
  router.get("/me", authenticate, getOwnProfile);
  router.patch(
    "/me",
    authenticate,
    validateRequest({ body: updateUserProfileSchema }),
    updateOwnProfile,
  );
  return router;
}

export function createAdminUsersRouter() {
  const router = express.Router();
  router.use(authenticate, authorize("ADMIN"));
  router.get(
    "/",
    validateRequest({ query: adminUsersQuerySchema }),
    getUsers,
  );
  router.get(
    "/:id",
    validateRequest({ params: userIdParamsSchema }),
    getUser,
  );
  router.patch(
    "/:id",
    validateRequest({
      params: userIdParamsSchema,
      body: updateUserProfileSchema,
    }),
    updateUser,
  );
  return router;
}
