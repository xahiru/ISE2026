import { beforeAll, beforeEach, describe, expect, it, vi } from "vitest";
import request from "supertest";

const { prismaMock } = vi.hoisted(() => ({
  prismaMock: {
    user: {
      findUnique: vi.fn(),
    },
    pricing: {
      findFirst: vi.fn(),
      updateMany: vi.fn(),
      create: vi.fn(),
    },
    rental: {
      findUnique: vi.fn(),
      update: vi.fn(),
      updateMany: vi.fn(),
    },
    bicycle: {
      update: vi.fn(),
      updateMany: vi.fn(),
    },
    payment: {
      findFirst: vi.fn(),
      findUnique: vi.fn(),
      findMany: vi.fn(),
      count: vi.fn(),
      updateMany: vi.fn(),
      create: vi.fn(),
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
  "test-secret-that-is-long-enough-for-payment-tests";
process.env.JWT_EXPIRES_IN = "1d";
process.env.DATABASE_URL =
  "postgresql://test:test@localhost:5432/ebrs_test?schema=public";
process.env.DIRECT_URL =
  "postgresql://test:test@localhost:5432/ebrs_test?schema=public";
process.env.CLIENT_ORIGINS = "http://localhost:3000";

const CUSTOMER_ID = "c9f76040-539a-4a2c-97c3-4fdb819b6f80";
const OTHER_CUSTOMER_ID = "d60fdc13-34f0-4461-bfb1-c98f43d63f8f";
const ADMIN_ID = "f89be786-e2d4-4618-9e03-7737861c734b";
const RENTAL_ID = "8d7e7d56-e35a-42f3-a101-99e06f21ad87";

let app;
let createApp;
let signAccessToken;
let customerToken;
let otherCustomerToken;
let adminToken;

function makeUser(id = CUSTOMER_ID, role = "CUSTOMER") {
  return {
    id,
    name: id === ADMIN_ID ? "Administrator" : "Rider One",
    email: id === ADMIN_ID ? "admin@example.com" : "rider@example.com",
    role,
  };
}

function makePricing(overrides = {}) {
  return {
    id: "c181ada6-8410-4c62-9cf6-25d34c20d2cb",
    unlockFee: "1.00",
    pricePerMinute: "0.1000",
    maximumDailyFee: "20.00",
    isActive: true,
    createdAt: new Date("2026-01-01T00:00:00.000Z"),
    updatedAt: new Date("2026-01-01T00:00:00.000Z"),
    ...overrides,
  };
}

function makeRental(overrides = {}) {
  return {
    id: RENTAL_ID,
    userId: CUSTOMER_ID,
    status: "COMPLETED",
    totalFee: "4.10",
    endTime: new Date("2026-01-01T10:30:00.000Z"),
    bicycle: {
      id: "75d4976b-5839-4ad0-88d5-140c0791f242",
      bicycleCode: "EB-001",
    },
    ...overrides,
  };
}

function makePayment(overrides = {}) {
  return {
    id: "b52244a0-964a-4efb-82a2-8943af9b0174",
    rentalId: RENTAL_ID,
    amount: "4.10",
    paymentMethod: "SIMULATED",
    paymentStatus: "PENDING",
    paidAt: null,
    createdAt: new Date("2026-01-01T10:30:00.000Z"),
    rental: {
      id: RENTAL_ID,
      userId: CUSTOMER_ID,
      passwordHash: "must-not-be-returned",
      status: "COMPLETED",
      startTime: new Date("2026-01-01T10:00:00.000Z"),
      endTime: new Date("2026-01-01T10:30:00.000Z"),
      bicycle: {
        id: "75d4976b-5839-4ad0-88d5-140c0791f242",
        bicycleCode: "EB-001",
        qrTokenHash: "must-not-be-returned",
      },
    },
    ...overrides,
  };
}

beforeAll(async () => {
  ({ createApp } = await import("../src/app.js"));
  ({ signAccessToken } = await import("../src/utils/jwt.js"));
});

beforeEach(() => {
  vi.clearAllMocks();
  app = createApp();
  customerToken = signAccessToken(makeUser());
  otherCustomerToken = signAccessToken(
    makeUser(OTHER_CUSTOMER_ID, "CUSTOMER"),
  );
  adminToken = signAccessToken(makeUser(ADMIN_ID, "ADMIN"));

  prismaMock.$transaction.mockImplementation(async (callback) =>
    callback(prismaMock),
  );
  prismaMock.user.findUnique.mockImplementation(async ({ where }) =>
    makeUser(where.id, where.id === ADMIN_ID ? "ADMIN" : "CUSTOMER"),
  );

  prismaMock.pricing.findFirst.mockResolvedValue(makePricing());
  prismaMock.pricing.updateMany.mockResolvedValue({ count: 1 });
  prismaMock.pricing.create.mockImplementation(async ({ data }) => ({
    ...makePricing(),
    ...data,
  }));

  prismaMock.rental.findUnique.mockResolvedValue(makeRental());
  prismaMock.payment.findFirst.mockResolvedValue(makePayment());
  prismaMock.payment.findUnique.mockResolvedValue(
    makePayment({ paymentStatus: "PAID", paidAt: new Date() }),
  );
  prismaMock.payment.findMany.mockResolvedValue([makePayment()]);
  prismaMock.payment.count.mockResolvedValue(1);
  prismaMock.payment.updateMany.mockResolvedValue({ count: 1 });
  prismaMock.payment.create.mockImplementation(async ({ data }) => ({
    ...makePayment(),
    ...data,
  }));
});

describe("pricing APIs", () => {
  it("returns only the active pricing record to authenticated users", async () => {
    const response = await request(app)
      .get("/api/v1/pricing")
      .set("Authorization", `Bearer ${customerToken}`);

    expect(response.status).toBe(200);
    expect(response.body.data.pricing).toMatchObject({
      unlockFee: 1,
      pricePerMinute: 0.1,
      maximumDailyFee: 20,
    });
    expect(response.body.data.pricing.isActive).toBeUndefined();
    expect(prismaMock.pricing.findFirst).toHaveBeenCalledWith(
      expect.objectContaining({ where: { isActive: true } }),
    );
  });

  it("returns 404 when no active pricing is configured", async () => {
    prismaMock.pricing.findFirst.mockResolvedValue(null);

    const response = await request(app)
      .get("/api/v1/pricing")
      .set("Authorization", `Bearer ${customerToken}`);

    expect(response.status).toBe(404);
  });

  it("creates a new historical pricing record and retires the previous active row", async () => {
    const response = await request(app)
      .patch("/api/v1/admin/pricing")
      .set("Authorization", `Bearer ${adminToken}`)
      .send({
        unlockFee: "2.50",
        pricePerMinute: "0.1250",
        maximumDailyFee: "25.00",
      });

    expect(response.status).toBe(200);
    expect(response.body.data.pricing).toMatchObject({
      unlockFee: 2.5,
      pricePerMinute: 0.125,
      maximumDailyFee: 25,
    });
    expect(prismaMock.$transaction).toHaveBeenCalledOnce();
    expect(prismaMock.pricing.updateMany).toHaveBeenCalledWith({
      where: { id: makePricing().id, isActive: true },
      data: { isActive: false },
    });
    expect(prismaMock.pricing.create).toHaveBeenCalledWith(
      expect.objectContaining({
        data: {
          unlockFee: "2.50",
          pricePerMinute: "0.1250",
          maximumDailyFee: "25.00",
          isActive: true,
        },
      }),
    );
  });

  it("creates active pricing even when no active record exists yet", async () => {
    prismaMock.pricing.findFirst.mockResolvedValue(null);

    const response = await request(app)
      .patch("/api/v1/admin/pricing")
      .set("Authorization", `Bearer ${adminToken}`)
      .send({
        unlockFee: 0,
        pricePerMinute: 0.1,
        maximumDailyFee: null,
      });

    expect(response.status).toBe(200);
    expect(prismaMock.pricing.updateMany).not.toHaveBeenCalled();
    expect(prismaMock.pricing.create).toHaveBeenCalledWith(
      expect.objectContaining({
        data: {
          unlockFee: "0.00",
          pricePerMinute: "0.1000",
          maximumDailyFee: null,
          isActive: true,
        },
      }),
    );
  });

  it("rejects customers and invalid pricing values", async () => {
    const forbidden = await request(app)
      .patch("/api/v1/admin/pricing")
      .set("Authorization", `Bearer ${customerToken}`)
      .send({
        unlockFee: "2.50",
        pricePerMinute: "0.1250",
        maximumDailyFee: "25.00",
      });
    const invalid = await request(app)
      .patch("/api/v1/admin/pricing")
      .set("Authorization", `Bearer ${adminToken}`)
      .send({
        unlockFee: "-1.00",
        pricePerMinute: "0.123456",
        maximumDailyFee: "-0.01",
      });

    expect(forbidden.status).toBe(403);
    expect(invalid.status).toBe(400);
    expect(prismaMock.$transaction).not.toHaveBeenCalled();
  });
});

describe("simulated payments", () => {
  it("marks the pending attempt paid with a server timestamp", async () => {
    const response = await request(app)
      .post(`/api/v1/payments/${RENTAL_ID}/pay`)
      .set("Authorization", `Bearer ${customerToken}`)
      .send();

    expect(response.status).toBe(200);
    expect(response.body.data.payment.paymentStatus).toBe("PAID");
    expect(response.body.data.payment.paidAt).toBeTruthy();
    expect(prismaMock.payment.updateMany).toHaveBeenCalledWith(
      expect.objectContaining({
        where: {
          id: makePayment().id,
          paymentStatus: "PENDING",
        },
        data: expect.objectContaining({
          paymentStatus: "PAID",
          paidAt: expect.any(Date),
        }),
      }),
    );
  });

  it("supports deterministic failure in test mode without changing rental or bicycle state", async () => {
    prismaMock.payment.updateMany.mockImplementation(async ({ data }) => ({
      count: data.paymentStatus === "FAILED" ? 1 : 0,
    }));
    prismaMock.payment.findUnique.mockResolvedValue(
      makePayment({ paymentStatus: "FAILED" }),
    );

    const response = await request(app)
      .post(`/api/v1/payments/${RENTAL_ID}/pay`)
      .set("Authorization", `Bearer ${customerToken}`)
      .send({ simulateFailure: true });

    expect(response.status).toBe(200);
    expect(response.body.data.payment.paymentStatus).toBe("FAILED");
    expect(response.body.data.payment.paidAt).toBeNull();
    expect(prismaMock.payment.updateMany.mock.calls[0][0].data).toMatchObject({
      paymentStatus: "FAILED",
      paidAt: null,
    });
    expect(prismaMock.rental.findUnique).toHaveBeenCalledOnce();
    expect(prismaMock.rental.update).not.toHaveBeenCalled();
    expect(prismaMock.rental.updateMany).not.toHaveBeenCalled();
    expect(prismaMock.bicycle.update).not.toHaveBeenCalled();
    expect(prismaMock.bicycle.updateMany).not.toHaveBeenCalled();
  });

  it("rejects simulated failures in production", async () => {
    const { env } = await import("../src/config/env.js");
    const originalNodeEnv = env.NODE_ENV;
    env.NODE_ENV = "production";

    try {
      const response = await request(app)
        .post(`/api/v1/payments/${RENTAL_ID}/pay`)
        .set("Authorization", `Bearer ${customerToken}`)
        .send({ simulateFailure: true });

      expect(response.status).toBe(400);
      expect(response.body.error.code).toBe("SIMULATION_OPTION_DISABLED");
      expect(prismaMock.$transaction).not.toHaveBeenCalled();
    } finally {
      env.NODE_ENV = originalNodeEnv;
    }
  });

  it("creates a new payment attempt when retrying after a failure", async () => {
    prismaMock.payment.findFirst.mockResolvedValue(
      makePayment({ paymentStatus: "FAILED" }),
    );

    const response = await request(app)
      .post(`/api/v1/payments/${RENTAL_ID}/pay`)
      .set("Authorization", `Bearer ${customerToken}`)
      .send();

    expect(response.status).toBe(200);
    expect(prismaMock.payment.create).toHaveBeenCalledWith(
      expect.objectContaining({
        data: expect.objectContaining({
          rentalId: RENTAL_ID,
          amount: "4.10",
          paymentStatus: "PAID",
        }),
      }),
    );
  });

  it("rejects another customer's payment and active rentals", async () => {
    prismaMock.rental.findUnique.mockResolvedValue(makeRental());
    const notOwner = await request(app)
      .post(`/api/v1/payments/${RENTAL_ID}/pay`)
      .set("Authorization", `Bearer ${otherCustomerToken}`)
      .send();

    prismaMock.rental.findUnique.mockResolvedValue(
      makeRental({ status: "ACTIVE" }),
    );
    const activeRental = await request(app)
      .post(`/api/v1/payments/${RENTAL_ID}/pay`)
      .set("Authorization", `Bearer ${customerToken}`)
      .send();

    expect(notOwner.status).toBe(403);
    expect(activeRental.status).toBe(409);
    expect(prismaMock.payment.updateMany).not.toHaveBeenCalled();
    expect(prismaMock.payment.create).not.toHaveBeenCalled();
  });

  it("does not allow paying a rental that is already paid", async () => {
    prismaMock.payment.findFirst.mockResolvedValue(
      makePayment({ paymentStatus: "PAID" }),
    );

    const response = await request(app)
      .post(`/api/v1/payments/${RENTAL_ID}/pay`)
      .set("Authorization", `Bearer ${customerToken}`)
      .send();

    expect(response.status).toBe(409);
    expect(prismaMock.payment.create).not.toHaveBeenCalled();
  });

  it("lists owner payment history and restricts admin listings", async () => {
    const history = await request(app)
      .get("/api/v1/payments/history?page=2&limit=5")
      .set("Authorization", `Bearer ${customerToken}`);
    const forbidden = await request(app)
      .get("/api/v1/admin/payments")
      .set("Authorization", `Bearer ${customerToken}`);
    const adminList = await request(app)
      .get("/api/v1/admin/payments?page=2&limit=5&paymentStatus=FAILED")
      .set("Authorization", `Bearer ${adminToken}`);

    expect(history.status).toBe(200);
    expect(history.body.data.pagination).toMatchObject({
      page: 2,
      limit: 5,
      total: 1,
    });
    expect(history.body.data.payments[0].rentalId).toBeUndefined();
    expect(history.text).not.toContain("must-not-be-returned");
    expect(forbidden.status).toBe(403);
    expect(adminList.status).toBe(200);
    expect(prismaMock.payment.findMany).toHaveBeenCalledWith(
      expect.objectContaining({
        where: { paymentStatus: "FAILED" },
        skip: 5,
        take: 5,
      }),
    );
  });
});
