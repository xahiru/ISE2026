import { beforeAll, beforeEach, describe, expect, it, vi } from "vitest";
import request from "supertest";

const { prismaMock } = vi.hoisted(() => ({
  prismaMock: {
    user: {
      findUnique: vi.fn(),
      groupBy: vi.fn(),
    },
    station: {
      count: vi.fn(),
    },
    bicycle: {
      groupBy: vi.fn(),
    },
    rental: {
      groupBy: vi.fn(),
    },
    payment: {
      groupBy: vi.fn(),
    },
    $transaction: vi.fn(),
  },
}));

vi.mock("../src/config/database.js", () => ({
  prisma: prismaMock,
}));

process.env.NODE_ENV = "test";
process.env.PORT = "5000";
process.env.JWT_SECRET =
  "test-secret-that-is-long-enough-for-dashboard-tests";
process.env.JWT_EXPIRES_IN = "1d";
process.env.DATABASE_URL =
  "postgresql://test:test@localhost:5432/ebrs_test?schema=public";
process.env.DIRECT_URL =
  "postgresql://test:test@localhost:5432/ebrs_test?schema=public";
process.env.CLIENT_ORIGINS = "http://localhost:3000";

const CUSTOMER_ID = "c9f76040-539a-4a2c-97c3-4fdb819b6f80";
const ADMIN_ID = "f89be786-e2d4-4618-9e03-7737861c734b";

let app;
let createApp;
let signAccessToken;
let customerToken;
let adminToken;

beforeAll(async () => {
  ({ createApp } = await import("../src/app.js"));
  ({ signAccessToken } = await import("../src/utils/jwt.js"));
});

beforeEach(() => {
  vi.clearAllMocks();
  app = createApp();
  customerToken = signAccessToken({
    id: CUSTOMER_ID,
    role: "CUSTOMER",
  });
  adminToken = signAccessToken({
    id: ADMIN_ID,
    role: "ADMIN",
  });

  prismaMock.$transaction.mockImplementation(async (callback) =>
    callback(prismaMock),
  );
  prismaMock.user.findUnique.mockImplementation(async ({ where }) => ({
    id: where.id,
    name: "Dashboard User",
    email: "dashboard@example.com",
    role: where.id === ADMIN_ID ? "ADMIN" : "CUSTOMER",
  }));
  prismaMock.user.groupBy.mockResolvedValue([
    { role: "CUSTOMER", _count: { _all: 7 } },
    { role: "ADMIN", _count: { _all: 2 } },
  ]);
  prismaMock.station.count.mockResolvedValue(4);
  prismaMock.bicycle.groupBy.mockResolvedValue([
    { status: "AVAILABLE", _count: { _all: 8 } },
    { status: "RENTED", _count: { _all: 3 } },
    { status: "MAINTENANCE", _count: { _all: 2 } },
    { status: "RETIRED", _count: { _all: 1 } },
  ]);
  prismaMock.rental.groupBy.mockResolvedValue([
    { status: "ACTIVE", _count: { _all: 3 } },
    { status: "COMPLETED", _count: { _all: 12 } },
    { status: "CANCELLED", _count: { _all: 1 } },
  ]);
  prismaMock.payment.groupBy.mockResolvedValue([
    { paymentStatus: "PENDING", _count: { _all: 2 }, _sum: { amount: "10.00" } },
    { paymentStatus: "PAID", _count: { _all: 10 }, _sum: { amount: "246.75" } },
    { paymentStatus: "FAILED", _count: { _all: 1 }, _sum: { amount: "5.00" } },
  ]);
});

describe("admin dashboard statistics", () => {
  it("returns counts and totals derived from database queries", async () => {
    const response = await request(app)
      .get("/api/v1/admin/dashboard/stats")
      .set("Authorization", `Bearer ${adminToken}`);

    expect(response.status).toBe(200);
    expect(response.body.data.stats).toEqual({
      users: {
        total: 9,
        customers: 7,
        admins: 2,
      },
      stations: {
        total: 4,
      },
      bicycles: {
        total: 14,
        available: 8,
        rented: 3,
        maintenance: 2,
        retired: 1,
      },
      rentals: {
        total: 16,
        active: 3,
        completed: 12,
        cancelled: 1,
      },
      payments: {
        total: 13,
        pending: 2,
        paid: 10,
        failed: 1,
        paidAmount: "246.75",
      },
    });
    expect(prismaMock.$transaction).toHaveBeenCalledWith(
      expect.any(Function),
      { isolationLevel: "RepeatableRead", timeout: 15_000 },
    );
    expect(prismaMock.user.groupBy).toHaveBeenCalledWith({
      by: ["role"],
      _count: { _all: true },
    });
    expect(prismaMock.payment.groupBy).toHaveBeenCalledWith({
      by: ["paymentStatus"],
      _count: { _all: true },
      _sum: { amount: true },
    });
    expect(response.text).not.toContain("passwordHash");
    expect(response.text).not.toContain("qrTokenHash");
  });

  it("returns zero counts and a zero paid total for an empty database", async () => {
    prismaMock.user.groupBy.mockResolvedValue([]);
    prismaMock.station.count.mockResolvedValue(0);
    prismaMock.bicycle.groupBy.mockResolvedValue([]);
    prismaMock.rental.groupBy.mockResolvedValue([]);
    prismaMock.payment.groupBy.mockResolvedValue([]);

    const response = await request(app)
      .get("/api/v1/admin/dashboard/stats")
      .set("Authorization", `Bearer ${adminToken}`);

    expect(response.status).toBe(200);
    expect(response.body.data.stats).toEqual({
      users: { total: 0, customers: 0, admins: 0 },
      stations: { total: 0 },
      bicycles: {
        total: 0,
        available: 0,
        rented: 0,
        maintenance: 0,
        retired: 0,
      },
      rentals: { total: 0, active: 0, completed: 0, cancelled: 0 },
      payments: {
        total: 0,
        pending: 0,
        paid: 0,
        failed: 0,
        paidAmount: "0.00",
      },
    });
  });

  it("rejects customers and unauthenticated callers for every admin API family", async () => {
    const adminPaths = [
      "/api/v1/admin/dashboard/stats",
      "/api/v1/admin/rentals",
      "/api/v1/admin/users",
      "/api/v1/admin/payments",
    ];

    for (const path of adminPaths) {
      const anonymous = await request(app).get(path);
      const customer = await request(app)
        .get(path)
        .set("Authorization", `Bearer ${customerToken}`);

      expect(anonymous.status, `${path} should require authentication`).toBe(
        401,
      );
      expect(customer.status, `${path} should require admin role`).toBe(403);
    }
  });
});
