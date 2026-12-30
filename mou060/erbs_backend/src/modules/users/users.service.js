import { prisma } from "../../config/database.js";
import { ApiError } from "../../utils/ApiError.js";
import { paginationOptions, paginationResult } from "../../utils/pagination.js";
import { throwPrismaError } from "../../utils/prismaErrors.js";

const safeUserSelect = {
  id: true,
  name: true,
  email: true,
  role: true,
  createdAt: true,
  updatedAt: true,
};

function toSafeUser(user) {
  return {
    id: user.id,
    name: user.name,
    email: user.email,
    role: user.role,
    createdAt: user.createdAt,
    updatedAt: user.updatedAt,
  };
}

export async function getUserProfile(id) {
  const user = await prisma.user.findUnique({
    where: { id },
    select: safeUserSelect,
  });

  if (!user) {
    throw new ApiError(404, "User not found", "NOT_FOUND");
  }

  return toSafeUser(user);
}

export async function updateUserProfile(id, data) {
  try {
    const user = await prisma.user.update({
      where: { id },
      data,
      select: safeUserSelect,
    });
    return toSafeUser(user);
  } catch (error) {
    throwPrismaError(error, {
      unique: "An account with this email already exists",
      notFound: "User not found",
    });
  }
}

export async function listUsers(query) {
  const where = {
    ...(query.role ? { role: query.role } : {}),
    ...(query.search
      ? {
          OR: [
            { name: { contains: query.search, mode: "insensitive" } },
            { email: { contains: query.search, mode: "insensitive" } },
          ],
        }
      : {}),
  };
  const [users, total] = await Promise.all([
    prisma.user.findMany({
      where,
      ...paginationOptions(query),
      orderBy: { createdAt: "desc" },
      select: safeUserSelect,
    }),
    prisma.user.count({ where }),
  ]);

  return {
    users: users.map(toSafeUser),
    pagination: paginationResult(query.page, query.limit, total),
  };
}
