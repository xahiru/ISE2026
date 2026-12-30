import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { randomUUID } from "node:crypto";
import request from "supertest";
import {
  disconnectIntegrationContext,
  getIntegrationContext,
  integrationEnabled,
} from "./helpers.js";

describe.skipIf(!integrationEnabled)("PostgreSQL authentication integration", () => {
  let context;
  let userId;
  const email = `auth-${randomUUID()}@example.test`;
  const password = "integration-test-password";

  beforeAll(async () => {
    context = await getIntegrationContext();
  });

  afterAll(async () => {
    if (userId) {
      await context.prisma.user.deleteMany({ where: { id: userId } });
    }
    await disconnectIntegrationContext();
  });

  it("rejects unauthenticated access, persists registration, then serves the logged-in profile", async () => {
    const unauthenticated = await request(context.app).get("/api/v1/auth/me");
    expect(unauthenticated.status).toBe(401);

    const registration = await request(context.app)
      .post("/api/v1/auth/register")
      .send({ name: "Integration Rider", email, password });

    userId = registration.body.data?.user?.id;
    expect(registration.status).toBe(201);
    expect(registration.body.data.user.passwordHash).toBeUndefined();
    expect(registration.body.data.token).toEqual(expect.any(String));

    const storedUser = await context.prisma.user.findUnique({
      where: { id: userId },
    });
    expect(storedUser.email).toBe(email);
    expect(storedUser.passwordHash).not.toBe(password);

    const login = await request(context.app)
      .post("/api/v1/auth/login")
      .send({ email, password });
    expect(login.status).toBe(200);

    const profile = await request(context.app)
      .get("/api/v1/auth/me")
      .set("Authorization", `Bearer ${login.body.data.token}`);
    expect(profile.status).toBe(200);
    expect(profile.body.data.user).toMatchObject({
      id: userId,
      email,
      role: "CUSTOMER",
    });
  }, 30_000);
});
