import { prisma } from "../../config/database.js";
import { ApiError } from "../../utils/ApiError.js";
import { signAccessToken } from "../../utils/jwt.js";
import { hashPassword, verifyPassword } from "../../utils/password.js";

const safeUserSelect = {
  id: true,
  name: true,
  email: true,
  role: true,
};

function toSafeUser(user) {
  return {
    id: user.id,
    name: user.name,
    email: user.email,
    role: user.role,
  };
}

export async function registerCustomer(input) {
  const existingUser = await prisma.user.findUnique({
    where: { email: input.email },
    select: { id: true },
  });

  if (existingUser) {
    throw new ApiError(409, "An account with this email already exists", "EMAIL_ALREADY_REGISTERED");
  }

  const passwordHash = await hashPassword(input.password);
  let user;

  try {
    user = await prisma.user.create({
      data: {
        name: input.name,
        email: input.email,
        passwordHash,
        role: "CUSTOMER",
      },
      select: safeUserSelect,
    });
  } catch (error) {
    if (error?.code === "P2002") {
      throw new ApiError(409, "An account with this email already exists", "EMAIL_ALREADY_REGISTERED");
    }
    throw error;
  }

  const safeUser = toSafeUser(user);
  return {
    user: safeUser,
    token: signAccessToken(safeUser),
  };
}

export async function loginCustomer(input) {
  const user = await prisma.user.findUnique({
    where: { email: input.email },
    select: {
      ...safeUserSelect,
      passwordHash: true,
    },
  });

  if (!user || !(await verifyPassword(input.password, user.passwordHash))) {
    throw new ApiError(401, "Invalid email or password", "INVALID_CREDENTIALS");
  }

  const safeUser = toSafeUser(user);
  return {
    user: safeUser,
    token: signAccessToken(safeUser),
  };
}
