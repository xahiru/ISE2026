import { successResponse } from "../../utils/ApiResponse.js";
import { loginCustomer, registerCustomer } from "./auth.service.js";

export async function register(req, res) {
  const result = await registerCustomer(req.validated.body);
  return successResponse(res, 201, "Account registered successfully", result);
}

export async function login(req, res) {
  const result = await loginCustomer(req.validated.body);
  return successResponse(res, 200, "Login successful", result);
}

export function getCurrentUser(req, res) {
  return successResponse(res, 200, "Authenticated user", {
    user: req.user,
  });
}

export function logout(req, res) {
  return successResponse(
    res,
    200,
    "Logout is stateless: delete this token on the client; it remains valid until it expires",
    { revoked: false },
  );
}
