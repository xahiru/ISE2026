import { successResponse } from "../../utils/ApiResponse.js";
import {
  getUserProfile,
  listUsers,
  updateUserProfile,
} from "./users.service.js";

export async function getOwnProfile(req, res) {
  const user = await getUserProfile(req.user.id);
  return successResponse(res, 200, "User profile", { user });
}

export async function updateOwnProfile(req, res) {
  const user = await updateUserProfile(req.user.id, req.validated.body);
  return successResponse(res, 200, "User profile updated", { user });
}

export async function getUsers(req, res) {
  const result = await listUsers(req.validated.query);
  return successResponse(res, 200, "Users", result);
}

export async function getUser(req, res) {
  const user = await getUserProfile(req.validated.params.id);
  return successResponse(res, 200, "User details", { user });
}

export async function updateUser(req, res) {
  const user = await updateUserProfile(
    req.validated.params.id,
    req.validated.body,
  );
  return successResponse(res, 200, "User profile updated", { user });
}
