import { ApiError } from "../utils/ApiError.js";

const requestParts = ["params", "query", "body"];

export function validateRequest(schemas) {
  return function requestValidator(req, res, next) {
    const validated = {};

    for (const part of requestParts) {
      const schema = schemas[part];
      if (!schema) {
        continue;
      }

      const result = schema.safeParse(req[part]);
      if (!result.success) {
        const details = result.error.issues.map((issue) => ({
          field: issue.path.join("."),
          message: issue.message,
        }));
        next(new ApiError(400, "Request validation failed", "VALIDATION_ERROR", details));
        return;
      }

      validated[part] = result.data;
    }

    req.validated = validated;
    next();
  };
}
