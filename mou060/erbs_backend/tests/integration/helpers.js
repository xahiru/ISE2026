import "dotenv/config";
import bcrypt from "bcryptjs";
import { randomUUID } from "node:crypto";

export const integrationEnabled = Boolean(process.env.TEST_DATABASE_URL);

if (integrationEnabled) {
  process.env.DATABASE_URL = process.env.TEST_DATABASE_URL;
  process.env.DIRECT_URL = process.env.TEST_DATABASE_URL;
  process.env.NODE_ENV = "test";
  process.env.JWT_SECRET =
    "local-integration-test-secret-that-is-never-used-in-production";
  process.env.JWT_EXPIRES_IN = "1h";
  process.env.CLIENT_ORIGINS = "http://localhost:3000";
}

let contextPromise;

export async function getIntegrationContext() {
  if (!integrationEnabled) {
    throw new Error("Set TEST_DATABASE_URL to run PostgreSQL integration tests");
  }

  contextPromise ??= Promise.all([
    import("../../src/config/database.js"),
    import("../../src/app.js"),
  ]).then(([database, appModule]) => ({
    prisma: database.prisma,
    app: appModule.createApp(),
  }));

  return contextPromise;
}

export async function createTestUser(prisma, role = "CUSTOMER") {
  const password = `Integration-${randomUUID()}-Password`;
  const user = await prisma.user.create({
    data: {
      name: "Integration Test User",
      email: `integration-${randomUUID()}@example.test`,
      passwordHash: await bcrypt.hash(password, 4),
      role,
    },
  });

  return { user, password };
}

export async function disconnectIntegrationContext() {
  if (contextPromise) {
    const { prisma } = await contextPromise;
    await prisma.$disconnect();
    contextPromise = undefined;
  }
}
