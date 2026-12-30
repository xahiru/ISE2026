import { prisma } from "../config/database.js";
import { ApiError } from "../utils/ApiError.js";
import { verifyAccessToken } from "../utils/jwt.js";

const authenticatedUserSelect = {
  id: true,
  name: true,
  email: true,
  role: true,
};

export async function authenticate(req, res, next) {
  const authorization = req.get("authorization") || "";
  const match = authorization.match(/^Bearer\s+(\S+)$/i);
  if (!match) {
    throw new ApiError(401, "Authentication required", "UNAUTHENTICATED");
  }

  const payload = verifyAccessToken(match[1]);
  const user = await prisma.user.findUnique({
    where: { id: payload.sub },
    select: authenticatedUserSelect,
  });

  if (!user) {
    throw new ApiError(401, "Authentication required", "UNAUTHENTICATED");
  }

  req.user = {
    id: user.id,
    name: user.name,
    email: user.email,
    role: user.role,
  };
  next();
}

export function authorize(...allowedRoles) {
  return function roleAuthorizer(req, res, next) {
    if (!req.user) {
      next(new ApiError(401, "Authentication required", "UNAUTHENTICATED"));
      return;
    }

    if (!allowedRoles.includes(req.user.role)) {
      next(new ApiError(403, "You do not have permission to access this resource", "FORBIDDEN"));
      return;
    }

    next();
  };
}
