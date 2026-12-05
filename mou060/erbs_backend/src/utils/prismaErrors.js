import { ApiError } from "./ApiError.js";

export function throwPrismaError(error, messages = {}) {
  if (error?.code === "P2002") {
    throw new ApiError(
      409,
      messages.unique || "A record with these values already exists",
      "CONFLICT",
    );
  }

  if (error?.code === "P2003") {
    throw new ApiError(
      409,
      messages.relation || "The resource is still referenced by related records",
      "RESOURCE_IN_USE",
    );
  }

  if (error?.code === "P2025") {
    throw new ApiError(404, messages.notFound || "Resource not found", "NOT_FOUND");
  }

  throw error;
}
