import { afterAll, beforeAll, describe, expect, it } from "vitest";
import request from "supertest";
import {
  createTestUser,
  disconnectIntegrationContext,
  getIntegrationContext,
  integrationEnabled,
} from "./helpers.js";

describe.skipIf(!integrationEnabled)("PostgreSQL resource integration", () => {
  let context;
  let admin;
  let token;
  let stationId;

  beforeAll(async () => {
    context = await getIntegrationContext();
    admin = await createTestUser(context.prisma, "ADMIN");
    const login = await request(context.app)
      .post("/api/v1/auth/login")
      .send({ email: admin.user.email, password: admin.password });

    if (login.status !== 200) {
      throw new Error(`Integration admin login failed with HTTP ${login.status}`);
    }
    token = login.body.data.token;
  });

  afterAll(async () => {
    if (stationId) {
      await context.prisma.station.deleteMany({ where: { id: stationId } });
    }
    if (admin) {
      await context.prisma.user.deleteMany({ where: { id: admin.user.id } });
    }
    await disconnectIntegrationContext();
  });

  it("requires authentication and persists an admin-created station for read-back", async () => {
    const unauthenticated = await request(context.app)
      .post("/api/v1/admin/stations")
      .send({ name: "Integration Station", address: "Test Avenue" });
    expect(unauthenticated.status).toBe(401);

    const created = await request(context.app)
      .post("/api/v1/admin/stations")
      .set("Authorization", `Bearer ${token}`)
      .send({ name: "Integration Station", address: "Test Avenue" });

    stationId = created.body.data?.station?.id;
    expect(created.status).toBe(201);
    expect(created.body.data.station).toMatchObject({
      name: "Integration Station",
      address: "Test Avenue",
    });

    const readBack = await request(context.app)
      .get(`/api/v1/stations/${stationId}`)
      .set("Authorization", `Bearer ${token}`);
    expect(readBack.status).toBe(200);
    expect(readBack.body.data.station.id).toBe(stationId);

    const storedStation = await context.prisma.station.findUnique({
      where: { id: stationId },
    });
    expect(storedStation.name).toBe("Integration Station");
  });
});
