import { beforeAll, beforeEach, describe, expect, it, vi } from "vitest";
import request from "supertest";
import { createHash } from "node:crypto";

const { prismaMock } = vi.hoisted(() => ({
  prismaMock: {
    user: {
      findUnique: vi.fn(),
      findMany: vi.fn(),
      count: vi.fn(),
      update: vi.fn(),
    },
    station: {
      findMany: vi.fn(),
      findUnique: vi.fn(),
      count: vi.fn(),
      create: vi.fn(),
      update: vi.fn(),
      delete: vi.fn(),
    },
    bicycle: {
      findMany: vi.fn(),
      findUnique: vi.fn(),
      count: vi.fn(),
      create: vi.fn(),
      update: vi.fn(),
    },
    rental: {
      count: vi.fn(),
    },
  },
}));

vi.mock("../src/config/database.js", () => ({
  prisma: prismaMock,
}));

process.env.NODE_ENV = "test";
process.env.PORT = "5000";
process.env.JWT_SECRET =
  "test-secret-that-is-long-enough-for-resource-tests";
process.env.JWT_EXPIRES_IN = "1d";
process.env.DATABASE_URL =
  "postgresql://test:test@localhost:5432/ebrs_test?schema=public";
process.env.DIRECT_URL =
  "postgresql://test:test@localhost:5432/ebrs_test?schema=public";
process.env.CLIENT_ORIGINS = "http://localhost:3000";

const CUSTOMER_ID = "c9f76040-539a-4a2c-97c3-4fdb819b6f80";
const ADMIN_ID = "f89be786-e2d4-4618-9e03-7737861c734b";
const STATION_ID = "36e0e90c-e694-4bb3-9c89-829733d21ae8";
const BICYCLE_ID = "75d4976b-5839-4ad0-88d5-140c0791f242";

let app;
let createApp;
let signAccessToken;
let customerToken;
let adminToken;

function makeUser(id = CUSTOMER_ID, role = "CUSTOMER") {
  return {
    id,
    name: "Rider One",
    email: "rider@example.com",
    passwordHash: "must-not-be-returned",
    role,
    createdAt: new Date("2026-01-01T00:00:00.000Z"),
    updatedAt: new Date("2026-01-02T00:00:00.000Z"),
  };
}

function makeStation() {
  return {
    id: STATION_ID,
    name: "University Station",
    address: "1 Campus Road",
    latitude: "51.500000",
    longitude: "-0.120000",
    createdAt: new Date("2026-01-01T00:00:00.000Z"),
    updatedAt: new Date("2026-01-02T00:00:00.000Z"),
  };
}

function makeBicycle(overrides = {}) {
  return {
    id: BICYCLE_ID,
    bicycleCode: "EB-001",
    bicycleType: "classic",
    batteryLevel: 85,
    status: "AVAILABLE",
    stationId: STATION_ID,
    station: {
      id: STATION_ID,
      name: "University Station",
    },
    qrTokenHash: "sensitive-qr-hash",
    createdAt: new Date("2026-01-01T00:00:00.000Z"),
    updatedAt: new Date("2026-01-02T00:00:00.000Z"),
    ...overrides,
  };
}

beforeAll(async () => {
  ({ createApp } = await import("../src/app.js"));
  ({ signAccessToken } = await import("../src/utils/jwt.js"));
});

beforeEach(() => {
  vi.clearAllMocks();
  customerToken = signAccessToken(makeUser());
  adminToken = signAccessToken(makeUser(ADMIN_ID, "ADMIN"));
  app = createApp();

  prismaMock.user.findUnique.mockImplementation(async ({ where }) =>
    where.id
      ? makeUser(where.id, where.id === ADMIN_ID ? "ADMIN" : "CUSTOMER")
      : null,
  );
  prismaMock.user.findMany.mockResolvedValue([makeUser(ADMIN_ID, "ADMIN")]);
  prismaMock.user.count.mockResolvedValue(1);
  prismaMock.user.update.mockImplementation(async ({ where, data }) => ({
    ...makeUser(where.id),
    ...data,
  }));

  prismaMock.station.findMany.mockResolvedValue([makeStation()]);
  prismaMock.station.findUnique.mockResolvedValue(makeStation());
  prismaMock.station.count.mockResolvedValue(1);
  prismaMock.station.create.mockImplementation(async ({ data }) => ({
    ...makeStation(),
    ...data,
  }));
  prismaMock.station.update.mockImplementation(async ({ data }) => ({
    ...makeStation(),
    ...data,
  }));
  prismaMock.station.delete.mockResolvedValue(makeStation());

  prismaMock.bicycle.findMany.mockResolvedValue([makeBicycle()]);
  prismaMock.bicycle.findUnique.mockResolvedValue(makeBicycle());
  prismaMock.bicycle.count.mockResolvedValue(0);
  prismaMock.bicycle.create.mockImplementation(async ({ data }) => ({
    ...makeBicycle(),
    ...data,
  }));
  prismaMock.bicycle.update.mockImplementation(async ({ data }) => ({
    ...makeBicycle(),
    ...data,
  }));
  prismaMock.rental.count.mockResolvedValue(0);
});

describe("user resource APIs", () => {
  it("returns and updates only the authenticated user's safe profile fields", async () => {
    const profile = await request(app)
      .get("/api/v1/users/me")
      .set("Authorization", `Bearer ${customerToken}`);
    const update = await request(app)
      .patch("/api/v1/users/me")
      .set("Authorization", `Bearer ${customerToken}`)
      .send({ name: "Updated Rider" });

    expect(profile.status).toBe(200);
    expect(profile.body.data.user.passwordHash).toBeUndefined();
    expect(update.status).toBe(200);
    expect(update.body.data.user.name).toBe("Updated Rider");
    expect(prismaMock.user.update).toHaveBeenCalledWith(
      expect.objectContaining({
        where: { id: CUSTOMER_ID },
        data: { name: "Updated Rider" },
      }),
    );
  });

  it("rejects role changes and forbids customers from admin user routes", async () => {
    const roleChange = await request(app)
      .patch("/api/v1/users/me")
      .set("Authorization", `Bearer ${customerToken}`)
      .send({ role: "ADMIN" });
    const adminList = await request(app)
      .get("/api/v1/admin/users")
      .set("Authorization", `Bearer ${customerToken}`);

    expect(roleChange.status).toBe(400);
    expect(adminList.status).toBe(403);
    expect(prismaMock.user.update).not.toHaveBeenCalled();
  });

  it("supports safe admin user listing, details, and profile-only updates", async () => {
    const list = await request(app)
      .get("/api/v1/admin/users?page=2&limit=1&role=CUSTOMER")
      .set("Authorization", `Bearer ${adminToken}`);
    const detail = await request(app)
      .get(`/api/v1/admin/users/${CUSTOMER_ID}`)
      .set("Authorization", `Bearer ${adminToken}`);
    const roleChange = await request(app)
      .patch(`/api/v1/admin/users/${CUSTOMER_ID}`)
      .set("Authorization", `Bearer ${adminToken}`)
      .send({ role: "ADMIN" });
    const update = await request(app)
      .patch(`/api/v1/admin/users/${CUSTOMER_ID}`)
      .set("Authorization", `Bearer ${adminToken}`)
      .send({ name: "Admin Updated Name" });

    expect(list.status).toBe(200);
    expect(list.body.data.pagination).toMatchObject({
      page: 2,
      limit: 1,
      total: 1,
    });
    expect(prismaMock.user.findMany).toHaveBeenCalledWith(
      expect.objectContaining({
        where: { role: "CUSTOMER" },
        skip: 1,
        take: 1,
      }),
    );
    expect(list.body.data.users[0].passwordHash).toBeUndefined();
    expect(detail.status).toBe(200);
    expect(detail.body.data.user.passwordHash).toBeUndefined();
    expect(roleChange.status).toBe(400);
    expect(update.status).toBe(200);
    expect(prismaMock.user.update).toHaveBeenCalledWith(
      expect.objectContaining({ data: { name: "Admin Updated Name" } }),
    );
  });
});

describe("station resource APIs", () => {
  it("supports authenticated station listing and detail reads", async () => {
    const list = await request(app)
      .get("/api/v1/stations?page=1&limit=10")
      .set("Authorization", `Bearer ${customerToken}`);
    const detail = await request(app)
      .get(`/api/v1/stations/${STATION_ID}`)
      .set("Authorization", `Bearer ${customerToken}`);

    expect(list.status).toBe(200);
    expect(list.body.data.stations[0]).toMatchObject({
      id: STATION_ID,
      latitude: 51.5,
      longitude: -0.12,
    });
    expect(detail.status).toBe(200);
    expect(detail.body.data.station.id).toBe(STATION_ID);
  });

  it("allows admins to create, update, and safely delete stations", async () => {
    const created = await request(app)
      .post("/api/v1/admin/stations")
      .set("Authorization", `Bearer ${adminToken}`)
      .send({ name: "New Station", address: "2 Campus Road" });
    const updated = await request(app)
      .patch(`/api/v1/admin/stations/${STATION_ID}`)
      .set("Authorization", `Bearer ${adminToken}`)
      .send({ name: "Renamed Station" });
    const deleted = await request(app)
      .delete(`/api/v1/admin/stations/${STATION_ID}`)
      .set("Authorization", `Bearer ${adminToken}`);

    expect(created.status).toBe(201);
    expect(updated.status).toBe(200);
    expect(deleted.status).toBe(200);
    expect(prismaMock.station.delete).toHaveBeenCalledWith(
      expect.objectContaining({ where: { id: STATION_ID } }),
    );
  });

  it("prevents customer administration and refuses to delete referenced stations", async () => {
    const forbidden = await request(app)
      .post("/api/v1/admin/stations")
      .set("Authorization", `Bearer ${customerToken}`)
      .send({ name: "New Station", address: "2 Campus Road" });
    prismaMock.bicycle.count.mockResolvedValue(1);
    const referenced = await request(app)
      .delete(`/api/v1/admin/stations/${STATION_ID}`)
      .set("Authorization", `Bearer ${adminToken}`);

    expect(forbidden.status).toBe(403);
    expect(referenced.status).toBe(409);
  });
});

describe("bicycle resource APIs", () => {
  it("supports safe list, available-list, and detail reads with filters", async () => {
    const list = await request(app)
      .get(`/api/v1/bicycles?stationId=${STATION_ID}&minBattery=50&page=1&limit=5`)
      .set("Authorization", `Bearer ${customerToken}`);
    const available = await request(app)
      .get("/api/v1/bicycles/available")
      .set("Authorization", `Bearer ${customerToken}`);
    const detail = await request(app)
      .get(`/api/v1/bicycles/${BICYCLE_ID}`)
      .set("Authorization", `Bearer ${customerToken}`);

    expect(list.status).toBe(200);
    expect(list.body.data.bicycles[0].qrTokenHash).toBeUndefined();
    expect(prismaMock.bicycle.findMany).toHaveBeenCalledWith(
      expect.objectContaining({
        where: expect.objectContaining({
          stationId: STATION_ID,
          batteryLevel: { gte: 50 },
        }),
        skip: 0,
        take: 5,
      }),
    );
    expect(available.status).toBe(200);
    expect(prismaMock.bicycle.findMany).toHaveBeenLastCalledWith(
      expect.objectContaining({
        where: expect.objectContaining({ status: "AVAILABLE" }),
      }),
    );
    expect(detail.status).toBe(200);
    expect(detail.body.data.bicycle.qrTokenHash).toBeUndefined();
  });

  it("creates and rotates one-time QR tokens without exposing their hashes", async () => {
    const created = await request(app)
      .post("/api/v1/admin/bicycles")
      .set("Authorization", `Bearer ${adminToken}`)
      .send({
        bicycleCode: " eb-002 ",
        bicycleType: "premium",
        batteryLevel: 90,
        stationId: STATION_ID,
      });

    expect(created.status).toBe(201);
    const token = created.body.data.qrToken;
    expect(token).toEqual(expect.any(String));
    expect(token.length).toBeGreaterThanOrEqual(40);
    expect(created.body.data.bicycle.qrTokenHash).toBeUndefined();
    expect(created.body.data.bicycle.bicycleType).toBe("premium");
    const createArgs = prismaMock.bicycle.create.mock.calls[0][0];
    expect(createArgs.data.bicycleCode).toBe("EB-002");
    expect(createArgs.data.bicycleType).toBe("premium");
    expect(createArgs.data.qrTokenHash).toBe(
      createHash("sha256").update(token).digest("hex"),
    );

    const rotated = await request(app)
      .post(`/api/v1/admin/bicycles/${BICYCLE_ID}/qr-token`)
      .set("Authorization", `Bearer ${adminToken}`);

    expect(rotated.status).toBe(200);
    expect(rotated.body.data.qrToken).not.toBe(token);
    expect(rotated.body.data.bicycle.qrTokenHash).toBeUndefined();
  });

  it("updates and soft-retires bicycles while protecting admin endpoints", async () => {
    const forbidden = await request(app)
      .post("/api/v1/admin/bicycles")
      .set("Authorization", `Bearer ${customerToken}`)
      .send({
        bicycleCode: "EB-003",
        batteryLevel: 75,
        stationId: STATION_ID,
      });
    const updated = await request(app)
      .patch(`/api/v1/admin/bicycles/${BICYCLE_ID}`)
      .set("Authorization", `Bearer ${adminToken}`)
      .send({ batteryLevel: 70, bicycleType: "city" });
    const retired = await request(app)
      .delete(`/api/v1/admin/bicycles/${BICYCLE_ID}`)
      .set("Authorization", `Bearer ${adminToken}`);

    expect(forbidden.status).toBe(403);
    expect(updated.status).toBe(200);
    expect(updated.body.data.bicycle.bicycleType).toBe("city");
    expect(retired.status).toBe(200);
    expect(prismaMock.bicycle.update).toHaveBeenLastCalledWith(
      expect.objectContaining({ data: { status: "RETIRED" } }),
    );
  });

  it("prevents changing bicycle station or status during an active rental", async () => {
    prismaMock.bicycle.findUnique.mockResolvedValue(
      makeBicycle({ status: "RENTED" }),
    );
    prismaMock.rental.count.mockResolvedValue(1);

    const response = await request(app)
      .patch(`/api/v1/admin/bicycles/${BICYCLE_ID}`)
      .set("Authorization", `Bearer ${adminToken}`)
      .send({ stationId: "8a66ce3d-4c56-4f3e-b884-0b1b76785c96" });

    expect(response.status).toBe(409);
    expect(prismaMock.bicycle.update).not.toHaveBeenCalled();
  });

  it("validates pagination and filters before database access", async () => {
    const response = await request(app)
      .get("/api/v1/bicycles?limit=101")
      .set("Authorization", `Bearer ${customerToken}`);

    expect(response.status).toBe(400);
    expect(prismaMock.bicycle.findMany).not.toHaveBeenCalled();
  });

  it("rejects bicycle types outside the supported set", async () => {
    const response = await request(app)
      .post("/api/v1/admin/bicycles")
      .set("Authorization", `Bearer ${adminToken}`)
      .send({
        bicycleCode: "EB-004",
        bicycleType: "mountain",
        batteryLevel: 75,
        stationId: STATION_ID,
      });

    expect(response.status).toBe(400);
    expect(prismaMock.bicycle.create).not.toHaveBeenCalled();
  });
});
