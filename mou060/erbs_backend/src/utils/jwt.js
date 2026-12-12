import jwt from "jsonwebtoken";
import { env } from "../config/env.js";
import { ApiError } from "./ApiError.js";

export function signAccessToken(user) {
  return jwt.sign(
    { role: user.role },
    env.JWT_SECRET,
    {
      algorithm: "HS256",
      expiresIn: env.JWT_EXPIRES_IN,
      subject: user.id,
    },
  );
}

export function verifyAccessToken(token) {
  let payload;

  try {
    payload = jwt.verify(token, env.JWT_SECRET, {
      algorithms: ["HS256"],
    });
  } catch (error) {
    if (error instanceof jwt.JsonWebTokenError) {
      throw new ApiError(401, "Authentication required", "UNAUTHENTICATED");
    }
    throw error;
  }

  if (
    typeof payload === "string" ||
    !payload ||
    typeof payload.sub !== "string"
  ) {
    throw new ApiError(401, "Authentication required", "UNAUTHENTICATED");
  }

  return payload;
}
