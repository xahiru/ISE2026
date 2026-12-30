import { beforeAll, beforeEach, describe, expect, it, vi } from "vitest";
import request from "supertest";
import bcrypt from "bcryptjs";
import jwt from "jsonwebtoken";
import express from "express";
import { z } from "zod";

const { prismaMock } = vi.hoisted(() => ({
  prismaMock: {
    user: {
      findUnique: vi.fn(),
      create: vi.fn(),
    },
  },
}));

vi.mock("../src/config/database.js", () => ({
  prisma: prismaMock,
}));

process.env.NODE_ENV = "test";
process.env.PORT = "5000";
process.env.JWT_SECRET =
  "test-secret-that-is-long-enough-for-authentication-tests";
process.env.JWT_EXPIRES_IN = "1d";
process.env.DATABASE_URL =
  "postgresql://test:test@localhost:5432/ebrs_test?schema=public";
process.env.DIRECT_URL =
  "postgresql://test:test@localhost:5432/ebrs_test?schema=public";
process.env.CLIENT_ORIGINS = "http://localhost:3000";

const PASSWORD = "correct-horse-battery-staple";
const CUSTOMER_ID = "c9f76040-539a-4a2c-97c3-4fdb819b6f80";
const ADMIN_ID = "f89be786-e2d4-4618-9e03-7737861c734b";

let app;
let createApp;
let authenticate;
let authorize;
let signAccessToken;
let validateRequest;
let errorHandler;
let passwordHash;

beforeAll(async () => {
  ({ createApp } = await import("../src/app.js"));
  ({ authenticate, authorize } = await import("../src/middleware/auth.js"));
  ({ signAccessToken } = await import("../src/utils/jwt.js"));
  ({ validateRequest } = await import("../src/middleware/validateRequest.js"));
  ({ errorHandler } = await import("../src/middleware/errorHandler.js"));
  passwordHash = await bcrypt.hash(PASSWORD, 4);
});

beforeEach(() => {
  vi.clearAllMocks();
  prismaMock.user.findUnique.mockResolvedValue(null);
  prismaMock.user.create.mockImplementation(async ({ data }) => ({
    id: CUSTOMER_ID,
    ...data,
    createdAt: new Date("2026-01-01T00:00:00.000Z"),
  }));
  app = createApp();
});

function makeUser(id = CUSTOMER_ID, role = "CUSTOMER") {
  return {
    id,
    name: "Rider One",
    email: "rider@example.com",
    passwordHash,
    role,
  };
}

describe("authentication API", () => {
  it("registers customers with a hashed password and returns a safe user", async () => {
    const response = await request(app)
      .post("/api/v1/auth/register")
      .send({
        name: "Rider One",
        email: " Rider@Example.com ",
        password: PASSWORD,
      });

    expect(response.status).toBe(201);
    expect(response.body.data.user).toEqual({
      id: CUSTOMER_ID,
      name: "Rider One",
      email: "rider@example.com",
      role: "CUSTOMER",
    });
    expect(response.body.data.user.passwordHash).toBeUndefined();
    expect(response.body.data.token).toEqual(expect.any(String));
    const createArgs = prismaMock.user.create.mock.calls[0][0];
    expect(createArgs.data.role).toBe("CUSTOMER");
    expect(createArgs.data.passwordHash).not.toBe(PASSWORD);
    expect(await bcrypt.compare(PASSWORD, createArgs.data.passwordHash)).toBe(
      true,
    );
    expect(createArgs.select.passwordHash).toBeUndefined();
  });

  it("rejects duplicate email addresses", async () => {
    prismaMock.user.findUnique.mockResolvedValue(makeUser());

    const response = await request(app)
      .post("/api/v1/auth/register")
      .send({
        name: "Rider One",
        email: "rider@example.com",
        password: PASSWORD,
      });

    expect(response.status).toBe(409);
    expect(response.body.error.code).toBe("EMAIL_ALREADY_REGISTERED");
    expect(prismaMock.user.create).not.toHaveBeenCalled();
  });

  it("maps a concurrent duplicate-email insert to a conflict response", async () => {
    prismaMock.user.create.mockRejectedValue({ code: "P2002" });

    const response = await request(app)
      .post("/api/v1/auth/register")
      .send({
        name: "Rider One",
        email: "rider@example.com",
        password: PASSWORD,
      });

    expect(response.status).toBe(409);
    expect(response.body.error.code).toBe("EMAIL_ALREADY_REGISTERED");
  });

  it("rejects attempts to set a role during public registration", async () => {
    const response = await request(app)
      .post("/api/v1/auth/register")
      .send({
        name: "Rider One",
        email: "rider@example.com",
        password: PASSWORD,
        role: "ADMIN",
      });

    expect(response.status).toBe(400);
    expect(prismaMock.user.create).not.toHaveBeenCalled();
  });

  it("logs in with valid credentials and serves the authenticated profile", async () => {
    prismaMock.user.findUnique.mockResolvedValue(makeUser());

    const login = await request(app)
      .post("/api/v1/auth/login")
      .send({ email: "rider@example.com", password: PASSWORD });

    expect(login.status).toBe(200);
    expect(login.body.data.user.passwordHash).toBeUndefined();
    expect(login.body.data.token).toEqual(expect.any(String));

    const profile = await request(app)
      .get("/api/v1/auth/me")
      .set("Authorization", `Bearer ${login.body.data.token}`);

    expect(profile.status).toBe(200);
    expect(profile.body.data.user).toEqual({
      id: CUSTOMER_ID,
      name: "Rider One",
      email: "rider@example.com",
      role: "CUSTOMER",
    });
  });

  it("uses the same generic response for unknown email and wrong password", async () => {
    const unknownEmail = await request(app)
      .post("/api/v1/auth/login")
      .send({ email: "unknown@example.com", password: PASSWORD });

    prismaMock.user.findUnique.mockResolvedValue(makeUser());
    const wrongPassword = await request(app)
      .post("/api/v1/auth/login")
      .send({ email: "rider@example.com", password: "incorrect-password" });

    expect(unknownEmail.status).toBe(401);
    expect(wrongPassword.status).toBe(401);
    expect(unknownEmail.body.message).toBe(wrongPassword.body.message);
  });

  it.each([
    ["missing", undefined],
    ["invalid", "not-a-valid-token"],
    [
      "expired",
      () =>
        jwt.sign(
          {},
          process.env.JWT_SECRET,
          {
            algorithm: "HS256",
            subject: CUSTOMER_ID,
            expiresIn: -1,
          },
        ),
    ],
  ])("rejects a %s bearer token", async (_label, tokenValue) => {
    const token = typeof tokenValue === "function" ? tokenValue() : tokenValue;
    const profileRequest = request(app).get("/api/v1/auth/me");
    if (token) {
      profileRequest.set("Authorization", `Bearer ${token}`);
    }

    const response = await profileRequest;

    expect(response.status).toBe(401);
  });

  it("denies customer access to admin-only middleware", async () => {
    prismaMock.user.findUnique.mockImplementation(async ({ where }) =>
      makeUser(where.id, where.id === ADMIN_ID ? "ADMIN" : "CUSTOMER"),
    );
    const roleApp = express();
    roleApp.get(
      "/admin",
      authenticate,
      authorize("ADMIN"),
      (_req, res) => res.sendStatus(204),
    );
    roleApp.use(errorHandler);
    const customerToken = signAccessToken(makeUser());
    const adminToken = signAccessToken(makeUser(ADMIN_ID, "ADMIN"));

    const denied = await request(roleApp)
      .get("/admin")
      .set("Authorization", `Bearer ${customerToken}`);
    const allowed = await request(roleApp)
      .get("/admin")
      .set("Authorization", `Bearer ${adminToken}`);

    expect(denied.status).toBe(403);
    expect(allowed.status).toBe(204);
  });

  it("documents stateless logout without claiming token revocation", async () => {
    const token = signAccessToken(makeUser());
    prismaMock.user.findUnique.mockResolvedValue(makeUser());

    const response = await request(app)
      .post("/api/v1/auth/logout")
      .set("Authorization", `Bearer ${token}`);

    expect(response.status).toBe(200);
    expect(response.body.data.revoked).toBe(false);
    expect(response.body.message).toMatch(/stateless|expires/i);
  });

  it("limits repeated login attempts", async () => {
    const responses = [];
    for (let attempt = 0; attempt < 11; attempt += 1) {
      responses.push(
        await request(app)
          .post("/api/v1/auth/login")
          .send({ email: "unknown@example.com", password: PASSWORD }),
      );
    }

    expect(responses.slice(0, 10).every((response) => response.status === 401))
      .toBe(true);
    expect(responses[10].status).toBe(429);
    expect(responses[10].body.error.code).toBe("RATE_LIMITED");
  });
});

describe("request validation middleware", () => {
  it("validates and exposes parsed params, query, and body", async () => {
    const validationApp = express();
    validationApp.use(express.json());
    validationApp.post(
      "/items/:itemId",
      validateRequest({
        params: z.object({ itemId: z.string().uuid() }),
        query: z.object({ limit: z.coerce.number().int().positive() }),
        body: z.object({ name: z.string().trim().min(1) }),
      }),
      (req, res) => res.json(req.validated),
    );
    validationApp.use(errorHandler);

    const response = await request(validationApp)
      .post(`/items/${CUSTOMER_ID}?limit=3`)
      .send({ name: "  bike  " });

    expect(response.status).toBe(200);
    expect(response.body).toEqual({
      params: { itemId: CUSTOMER_ID },
      query: { limit: 3 },
      body: { name: "bike" },
    });
  });
});
