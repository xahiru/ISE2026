import { beforeAll, beforeEach, describe, expect, it, vi } from "vitest";
import request from "supertest";
import { createHash } from "node:crypto";
import { createQrToken } from "../src/utils/qrToken.js";

const { prismaMock } = vi.hoisted(() => ({
  prismaMock: {
    user: {
      findUnique: vi.fn(),
    },
    bicycle: {
      findUnique: vi.fn(),
      updateMany: vi.fn(),
      update: vi.fn(),
    },
    rental: {
      findUnique: vi.fn(),
      findFirst: vi.fn(),
      findMany: vi.fn(),
      count: vi.fn(),
      create: vi.fn(),
      updateMany: vi.fn(),
    },
    pricing: {
      findFirst: vi.fn(),
    },
    payment: {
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
  "test-secret-that-is-long-enough-for-rental-tests";
process.env.JWT_EXPIRES_IN = "1d";
process.env.DATABASE_URL =
  "postgresql://test:test@localhost:5432/ebrs_test?schema=public";
process.env.DIRECT_URL =
  "postgresql://test:test@localhost:5432/ebrs_test?schema=public";
process.env.CLIENT_ORIGINS = "http://localhost:3000";

const CUSTOMER_ID = "c9f76040-539a-4a2c-97c3-4fdb819b6f80";
const OTHER_CUSTOMER_ID = "d60fdc13-34f0-4461-bfb1-c98f43d63f8f";
const ADMIN_ID = "f89be786-e2d4-4618-9e03-7737861c734b";
const BICYCLE_ID = "75d4976b-5839-4ad0-88d5-140c0791f242";
const RENTAL_ID = "8d7e7d56-e35a-42f3-a101-99e06f21ad87";
const STATION_ID = "36e0e90c-e694-4bb3-9c89-829733d21ae8";
const QR_TOKEN = "A".repeat(43);
const QR_TOKEN_HASH = createHash("sha256").update(QR_TOKEN).digest("hex");
const QR_CODE = `ebrs://bicycle/${QR_TOKEN}`;
const START_TIME = new Date("2026-12-05T10:00:00.000Z");
const END_TIME = new Date("2026-12-05T10:30:01.000Z");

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

function makeBicycle(overrides = {}) {
  return {
    id: BICYCLE_ID,
    bicycleCode: "EB-001",
    qrTokenHash: QR_TOKEN_HASH,
    batteryLevel: 85,
    status: "AVAILABLE",
    stationId: STATION_ID,
    station: { id: STATION_ID, name: "University Station" },
    ...overrides,
  };
}

function makePricing(overrides = {}) {
  return {
    id: "c181ada6-8410-4c62-9cf6-25d34c20d2cb",
    unlockFee: "1.00",
    pricePerMinute: "0.1000",
    maximumDailyFee: "20.00",
    ...overrides,
  };
}

function makeRental(overrides = {}) {
  return {
    id: RENTAL_ID,
    userId: CUSTOMER_ID,
    bicycleId: BICYCLE_ID,
    startTime: START_TIME,
    endTime: null,
    durationMinutes: null,
    totalFee: null,
    unlockFee: "1.00",
    pricePerMinute: "0.1000",
    maximumDailyFee: "20.00",
    status: "ACTIVE",
    bicycle: {
      id: BICYCLE_ID,
      bicycleCode: "EB-001",
      status: "RENTED",
      station: { id: STATION_ID, name: "University Station" },
    },
    user: { id: CUSTOMER_ID, name: "Rider One", email: "rider@example.com" },
    payments: [],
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
  prismaMock.bicycle.findUnique.mockResolvedValue(makeBicycle());
  prismaMock.bicycle.updateMany.mockResolvedValue({ count: 1 });
  prismaMock.bicycle.update.mockResolvedValue(makeBicycle({ status: "AVAILABLE" }));
  prismaMock.rental.findUnique.mockResolvedValue(makeRental());
  prismaMock.rental.findFirst.mockResolvedValue(null);
  prismaMock.rental.findMany.mockResolvedValue([makeRental()]);
  prismaMock.rental.count.mockResolvedValue(1);
  prismaMock.rental.create.mockImplementation(async ({ data }) => ({
    ...makeRental(),
    ...data,
  }));
  prismaMock.rental.updateMany.mockResolvedValue({ count: 1 });
  prismaMock.pricing.findFirst.mockResolvedValue(makePricing());
  prismaMock.payment.create.mockImplementation(async ({ data }) => ({
    id: "b52244a0-964a-4efb-82a2-8943af9b0174",
    ...data,
  }));
});

describe("QR scan preview", () => {
  it("returns safe preview and does not mutate rental or bicycle state", async () => {
    const response = await request(app)
      .post("/api/v1/rentals/scan")
      .set("Authorization", `Bearer ${customerToken}`)
      .send({ qrCode: QR_CODE });

    expect(response.status).toBe(200);
    expect(response.body.data).toMatchObject({
      bicycleId: BICYCLE_ID,
      bicycleCode: "EB-001",
      batteryLevel: 85,
      status: "AVAILABLE",
      station: { id: STATION_ID, name: "University Station" },
      pricing: { unlockFee: 1, pricePerMinute: 0.1, maximumDailyFee: 20 },
      canStartRental: true,
    });
    expect(prismaMock.bicycle.findUnique).toHaveBeenCalledWith(
      expect.objectContaining({ where: { qrTokenHash: QR_TOKEN_HASH } }),
    );
    expect(prismaMock.rental.create).not.toHaveBeenCalled();
    expect(prismaMock.bicycle.update).not.toHaveBeenCalled();
    expect(response.text).not.toContain(QR_TOKEN_HASH);
  });

  it.each([
    ["malformed", "ebrs://bicycle/not-a-token", 400],
    ["unknown", `ebrs://bicycle/${"B".repeat(43)}`, 404],
  ])("rejects %s QR codes safely", async (_label, qrCode, status) => {
    prismaMock.bicycle.findUnique.mockResolvedValue(null);

    const response = await request(app)
      .post("/api/v1/rentals/scan")
      .set("Authorization", `Bearer ${customerToken}`)
      .send({ qrCode });

    expect(response.status).toBe(status);
  });

  it.each(["RENTED", "MAINTENANCE", "RETIRED"])(
    "returns a non-startable preview for %s bicycles",
    async (status) => {
      prismaMock.bicycle.findUnique.mockResolvedValue(makeBicycle({ status }));

      const response = await request(app)
        .post("/api/v1/rentals/scan")
        .set("Authorization", `Bearer ${customerToken}`)
        .send({ qrCode: QR_CODE });

      expect(response.status).toBe(200);
      expect(response.body.data.canStartRental).toBe(false);
    },
  );

  it("returns a non-startable preview when the customer already has an active rental", async () => {
    prismaMock.rental.findFirst.mockResolvedValue(makeRental());

    const response = await request(app)
      .post("/api/v1/rentals/scan")
      .set("Authorization", `Bearer ${customerToken}`)
      .send({ qrCode: QR_CODE });

    expect(response.status).toBe(200);
    expect(response.body.data.canStartRental).toBe(false);
    expect(response.body.data.reason).toBe("ACTIVE_RENTAL_EXISTS");
  });
});

describe("rental start and active/history", () => {
  it("starts a rental with server timestamps and price snapshots", async () => {
    const response = await request(app)
      .post("/api/v1/rentals/start")
      .set("Authorization", `Bearer ${customerToken}`)
      .send({ qrCode: QR_CODE });

    expect(response.status).toBe(201);
    expect(response.body.data.rental.status).toBe("ACTIVE");
    expect(response.body.data.rental.userId).toBeUndefined();
    expect(prismaMock.$transaction).toHaveBeenCalledOnce();
    expect(prismaMock.bicycle.updateMany).toHaveBeenCalledWith(
      expect.objectContaining({
        where: { id: BICYCLE_ID, status: "AVAILABLE" },
        data: { status: "RENTED" },
      }),
    );
    const createArgs = prismaMock.rental.create.mock.calls[0][0];
    expect(createArgs.data.userId).toBe(CUSTOMER_ID);
    expect(createArgs.data.bicycleId).toBe(BICYCLE_ID);
    expect(createArgs.data.unlockFee).toBe("1.00");
    expect(createArgs.data.pricePerMinute).toBe("0.1000");
    expect(createArgs.data.startTime).toBeInstanceOf(Date);
  });

  it("rejects client-supplied rental ownership", async () => {
    const response = await request(app)
      .post("/api/v1/rentals/start")
      .set("Authorization", `Bearer ${customerToken}`)
      .send({ qrCode: QR_CODE, userId: OTHER_CUSTOMER_ID });

    expect(response.status).toBe(400);
    expect(prismaMock.$transaction).not.toHaveBeenCalled();
  });

  it("rejects an unavailable bicycle and a customer with another active rental", async () => {
    prismaMock.bicycle.updateMany.mockResolvedValue({ count: 0 });
    const unavailable = await request(app)
      .post("/api/v1/rentals/start")
      .set("Authorization", `Bearer ${customerToken}`)
      .send({ qrCode: QR_CODE });

    prismaMock.bicycle.updateMany.mockResolvedValue({ count: 1 });
    prismaMock.rental.findFirst.mockResolvedValue(makeRental());
    const active = await request(app)
      .post("/api/v1/rentals/start")
      .set("Authorization", `Bearer ${customerToken}`)
      .send({ qrCode: QR_CODE });

    expect(unavailable.status).toBe(409);
    expect(active.status).toBe(409);
    expect(prismaMock.rental.create).not.toHaveBeenCalled();
  });

  it("allows only one concurrent request for the same bicycle", async () => {
    let available = true;
    prismaMock.bicycle.updateMany.mockImplementation(async () => {
      if (!available) {
        return { count: 0 };
      }
      available = false;
      return { count: 1 };
    });

    const results = await Promise.all([
      request(app)
        .post("/api/v1/rentals/start")
        .set("Authorization", `Bearer ${customerToken}`)
        .send({ qrCode: QR_CODE }),
      request(app)
        .post("/api/v1/rentals/start")
        .set("Authorization", `Bearer ${otherCustomerToken}`)
        .send({ qrCode: QR_CODE }),
    ]);

    expect(results.map((result) => result.status).sort()).toEqual([201, 409]);
    expect(prismaMock.rental.create).toHaveBeenCalledOnce();
  });

  it("returns the caller's active rental and paginated rental history", async () => {
    prismaMock.rental.findFirst.mockResolvedValue(makeRental());

    const active = await request(app)
      .get("/api/v1/rentals/active")
      .set("Authorization", `Bearer ${customerToken}`);
    const history = await request(app)
      .get("/api/v1/rentals/history?page=2&limit=5")
      .set("Authorization", `Bearer ${customerToken}`);

    expect(active.status).toBe(200);
    expect(active.body.data.rental.id).toBe(RENTAL_ID);
    expect(history.status).toBe(200);
    expect(history.body.data.pagination).toMatchObject({
      page: 2,
      limit: 5,
      total: 1,
    });
    expect(prismaMock.rental.findMany).toHaveBeenCalledWith(
      expect.objectContaining({
        where: { userId: CUSTOMER_ID },
        skip: 5,
        take: 5,
      }),
    );
  });
});

describe("rental end and admin monitoring", () => {
  it("completes owned rental, rounds duration up, snapshots fee, and creates pending payment", async () => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(END_TIME);
    try {
      const response = await request(app)
        .post(`/api/v1/rentals/${RENTAL_ID}/end`)
        .set("Authorization", `Bearer ${customerToken}`);

      expect(response.status).toBe(200);
      expect(response.body.data.rental.durationMinutes).toBe(31);
      expect(response.body.data.rental.totalFee).toBe(4.1);
      expect(response.body.data.payment.paymentStatus).toBe("PENDING");
      expect(prismaMock.rental.updateMany).toHaveBeenCalledWith(
        expect.objectContaining({
          where: {
            id: RENTAL_ID,
            userId: CUSTOMER_ID,
            status: "ACTIVE",
          },
        }),
      );
      expect(prismaMock.bicycle.updateMany).toHaveBeenCalledWith(
        expect.objectContaining({
          where: { id: BICYCLE_ID, status: "RENTED" },
          data: { status: "AVAILABLE" },
        }),
      );
      expect(prismaMock.payment.create).toHaveBeenCalledOnce();
    } finally {
      vi.useRealTimers();
    }
  });

  it("prevents non-owners from ending another customer's rental", async () => {
    prismaMock.rental.findUnique.mockResolvedValue(
      makeRental({ userId: CUSTOMER_ID }),
    );

    const response = await request(app)
      .post(`/api/v1/rentals/${RENTAL_ID}/end`)
      .set("Authorization", `Bearer ${otherCustomerToken}`);

    expect(response.status).toBe(403);
    expect(prismaMock.rental.updateMany).not.toHaveBeenCalled();
  });

  it("rejects an already completed rental", async () => {
    prismaMock.rental.findUnique.mockResolvedValue(
      makeRental({ status: "COMPLETED" }),
    );

    const response = await request(app)
      .post(`/api/v1/rentals/${RENTAL_ID}/end`)
      .set("Authorization", `Bearer ${customerToken}`);

    expect(response.status).toBe(409);
    expect(prismaMock.rental.updateMany).not.toHaveBeenCalled();
  });

  it("rolls back completion if the bicycle state cannot be returned to available", async () => {
    prismaMock.bicycle.updateMany.mockResolvedValue({ count: 0 });

    const response = await request(app)
      .post(`/api/v1/rentals/${RENTAL_ID}/end`)
      .set("Authorization", `Bearer ${customerToken}`);

    expect(response.status).toBe(409);
    expect(prismaMock.payment.create).not.toHaveBeenCalled();
  });

  it("allows only administrators to access rental monitoring endpoints", async () => {
    const customerResponse = await request(app)
      .get("/api/v1/admin/rentals")
      .set("Authorization", `Bearer ${customerToken}`);
    const adminList = await request(app)
      .get(
        `/api/v1/admin/rentals?page=2&limit=5&status=COMPLETED&userId=${CUSTOMER_ID}&bicycleId=${BICYCLE_ID}`,
      )
      .set("Authorization", `Bearer ${adminToken}`);
    const adminResponse = await request(app)
      .get(`/api/v1/admin/rentals/${RENTAL_ID}`)
      .set("Authorization", `Bearer ${adminToken}`);

    expect(customerResponse.status).toBe(403);
    expect(adminList.status).toBe(200);
    expect(adminList.body.data.pagination).toMatchObject({
      page: 2,
      limit: 5,
      total: 1,
    });
    expect(prismaMock.rental.findMany).toHaveBeenCalledWith(
      expect.objectContaining({
        where: {
          status: "COMPLETED",
          userId: CUSTOMER_ID,
          bicycleId: BICYCLE_ID,
        },
        skip: 5,
        take: 5,
      }),
    );
    expect(adminResponse.status).toBe(200);
    expect(adminResponse.text).not.toContain(QR_TOKEN_HASH);
  });
});

describe("rental fee helpers", () => {
  it("rounds partial minutes up and computes fee with integer minor units", async () => {
    const { calculateBillableMinutes, calculateRentalFeeCents } =
      await import("../src/modules/rentals/rentals.service.js");

    expect(calculateBillableMinutes(START_TIME, new Date(START_TIME.getTime() + 1)))
      .toBe(1);
    expect(calculateBillableMinutes(START_TIME, new Date(START_TIME.getTime() + 60_000)))
      .toBe(1);
    expect(calculateBillableMinutes(START_TIME, new Date(START_TIME.getTime() + 60_001)))
      .toBe(2);
    expect(
      calculateRentalFeeCents({
        durationMinutes: 31,
        unlockFee: "1.00",
        pricePerMinute: "0.1000",
        maximumDailyFee: "20.00",
      }),
    ).toBe(410);
    expect(
      calculateRentalFeeCents({
        durationMinutes: 1,
        unlockFee: "0.00",
        pricePerMinute: "0.1050",
        maximumDailyFee: null,
      }),
    ).toBe(11);
    expect(
      calculateRentalFeeCents({
        durationMinutes: 1440,
        unlockFee: "1.00",
        pricePerMinute: "0.1000",
        maximumDailyFee: "20.00",
      }),
    ).toBe(2100);
  });
});
