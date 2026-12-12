import { beforeAll, describe, expect, it } from "vitest";
import request from "supertest";

process.env.NODE_ENV = "test";
process.env.PORT = "5000";
process.env.JWT_SECRET =
  "test-secret-that-is-long-enough-for-foundation-verification";
process.env.JWT_EXPIRES_IN = "1d";
process.env.DATABASE_URL =
  "postgresql://test:test@localhost:5432/ebrs_test?schema=public";
process.env.DIRECT_URL =
  "postgresql://test:test@localhost:5432/ebrs_test?schema=public";
process.env.CLIENT_ORIGINS = "http://localhost:3000";

let createApp;

beforeAll(async () => {
  ({ createApp } = await import("../src/app.js"));
});

describe("EBRS foundation", () => {
  it("responds successfully at the health endpoint", async () => {
    const response = await request(createApp()).get("/api/v1/health");

    expect(response.status).toBe(200);
    expect(response.body).toEqual({
      success: true,
      message: "EBRS API is healthy",
      data: {
        status: "ok",
      },
    });
  });

  it("returns a consistent not-found response", async () => {
    const response = await request(createApp()).get("/api/v1/missing");

    expect(response.status).toBe(404);
    expect(response.body).toEqual({
      success: false,
      message: "Route not found",
      error: {
        code: "NOT_FOUND",
      },
    });
  });

  it("rejects invalid JSON with a consistent error response", async () => {
    const response = await request(createApp())
      .post("/api/v1/health")
      .set("Content-Type", "application/json")
      .send('{"invalid":');

    expect(response.status).toBe(400);
    expect(response.body.success).toBe(false);
  });

  it("allows a configured CORS origin", async () => {
    const response = await request(createApp())
      .get("/api/v1/health")
      .set("Origin", "http://localhost:3000");

    expect(response.headers["access-control-allow-origin"]).toBe(
      "http://localhost:3000",
    );
  });
});
