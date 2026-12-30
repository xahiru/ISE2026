import { env } from "../config/env.js";

export function notFoundHandler(req, res) {
  res.status(404).json({
    success: false,
    message: "Route not found",
    error: {
      code: "NOT_FOUND",
    },
  });
}

export function errorHandler(error, req, res, next) {
  void next;

  const statusCode = error.statusCode || 500;
  const code =
    statusCode >= 500 ? "INTERNAL_ERROR" : error.code || "REQUEST_ERROR";

  if (statusCode >= 500) {
    console.error("Unhandled request error", {
      method: req.method,
      path: req.originalUrl,
      message: error.message,
    });
  }

  res.status(statusCode).json({
    success: false,
    message:
      statusCode >= 500 && env.NODE_ENV === "production"
        ? "An unexpected error occurred"
        : error.message || "An unexpected error occurred",
    error: {
      code,
      ...(error.details ? { details: error.details } : {}),
    },
  });
}
