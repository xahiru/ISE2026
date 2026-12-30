import { beforeAll, beforeEach, describe, expect, it, vi } from "vitest";
import request from "supertest";
import { ApiError } from "../src/utils/ApiError.js";

const { prismaMock, transactionMock, stripeMock } = vi.hoisted(() => ({
  prismaMock: {
    $transaction: vi.fn(),
    stripeWebhookEvent: {
      findUnique: vi.fn(),
    },
  },
  transactionMock: {
    payment: {
      findUnique: vi.fn(),
      findFirst: vi.fn(),
      updateMany: vi.fn(),
    },
    stripeWebhookEvent: {
      findUnique: vi.fn(),
      create: vi.fn(),
    },
  },
  stripeMock: {
    constructWebhookEvent: vi.fn(),
    createPaymentIntent: vi.fn(),
    retrievePaymentIntent: vi.fn(),
  },
}));

vi.mock("../src/config/database.js", () => ({
  prisma: prismaMock,
}));

vi.mock("../src/config/stripe.js", () => ({
  constructStripeWebhookEvent: stripeMock.constructWebhookEvent,
  createStripePaymentIntent: stripeMock.createPaymentIntent,
  retrieveStripePaymentIntent: stripeMock.retrievePaymentIntent,
  stripeClientSettings: {
    publishableKey: "pk_test_webhook_test_key",
    currency: "cny",
  },
}));

let app;
let createApp;
const PAYMENT_ID = "b52244a0-964a-4efb-82a2-8943af9b0174";
const RENTAL_ID = "8d7e7d56-e35a-42f3-a101-99e06f21ad87";
const PAYMENT_INTENT_ID = "pi_test_webhook_intent";
const EVENT_ID = "evt_test_webhook_event";

function makeEvent(overrides = {}) {
  return {
    id: EVENT_ID,
    type: "payment_intent.succeeded",
    created: 1_767_000_000,
    data: {
      object: {
        id: PAYMENT_INTENT_ID,
      },
    },
    ...overrides,
  };
}

function makePayment(overrides = {}) {
  return {
    id: PAYMENT_ID,
    rentalId: RENTAL_ID,
    paymentStatus: "PENDING",
    stripePaymentIntentId: PAYMENT_INTENT_ID,
    ...overrides,
  };
}

async function postEvent(event = makeEvent(), signature = "valid-signature") {
  stripeMock.constructWebhookEvent.mockReturnValue(event);
  if (signature !== "valid-signature") {
    stripeMock.constructWebhookEvent.mockImplementation(() => {
      throw new ApiError(
        400,
        "Invalid Stripe webhook signature",
        "STRIPE_WEBHOOK_SIGNATURE_INVALID",
      );
    });
  }
  return request(app)
    .post("/api/v1/webhooks/stripe")
    .set("Content-Type", "application/json")
    .set("stripe-signature", signature)
    .send(JSON.stringify(event));
}

beforeAll(async () => {
  ({ createApp } = await import("../src/app.js"));
});

beforeEach(() => {
  vi.clearAllMocks();
  app = createApp();

  transactionMock.payment.findUnique.mockResolvedValue(makePayment());
  transactionMock.payment.findFirst.mockResolvedValue(null);
  transactionMock.payment.updateMany.mockResolvedValue({ count: 1 });
  transactionMock.stripeWebhookEvent.findUnique.mockResolvedValue(null);
  transactionMock.stripeWebhookEvent.create.mockResolvedValue({ id: "stored" });
  prismaMock.$transaction.mockImplementation((callback) =>
    callback(transactionMock),
  );
  prismaMock.stripeWebhookEvent.findUnique.mockResolvedValue(null);
  stripeMock.constructWebhookEvent.mockImplementation((rawBody, signature) => {
    if (
      !Buffer.isBuffer(rawBody) ||
      signature !== "valid-signature"
    ) {
      throw new ApiError(
        400,
        "Invalid Stripe webhook signature",
        "STRIPE_WEBHOOK_SIGNATURE_INVALID",
      );
    }
    return makeEvent();
  });
});

describe("Stripe webhook endpoint", () => {
  it("verifies the raw body and marks a successful PaymentIntent as paid", async () => {
    const response = await postEvent();

    expect(response.status).toBe(200);
    expect(stripeMock.constructWebhookEvent).toHaveBeenCalledWith(
      expect.any(Buffer),
      "valid-signature",
    );
    expect(transactionMock.stripeWebhookEvent.create).toHaveBeenCalledWith({
      data: {
        stripeEventId: EVENT_ID,
        eventType: "payment_intent.succeeded",
      },
      select: { id: true },
    });
    expect(transactionMock.payment.updateMany).toHaveBeenCalledWith({
      where: {
        id: PAYMENT_ID,
        paymentStatus: { in: ["PENDING", "FAILED"] },
      },
      data: {
        paymentStatus: "PAID",
        paidAt: new Date(1_767_000_000 * 1000),
      },
    });
  });

  it.each([
    ["payment_intent.payment_failed", "FAILED"],
    ["payment_intent.canceled", "CANCELLED"],
  ])("maps %s into %s", async (eventType, paymentStatus) => {
    const response = await postEvent(
      makeEvent({ id: `evt_${paymentStatus.toLowerCase()}`, type: eventType }),
    );

    expect(response.status).toBe(200);
    expect(transactionMock.payment.updateMany).toHaveBeenCalledWith({
      where: { id: PAYMENT_ID, paymentStatus: "PENDING" },
      data: { paymentStatus },
    });
  });

  it("records processing events without changing the local pending status", async () => {
    const response = await postEvent(
      makeEvent({ type: "payment_intent.processing" }),
    );

    expect(response.status).toBe(200);
    expect(transactionMock.stripeWebhookEvent.create).toHaveBeenCalled();
    expect(transactionMock.payment.updateMany).not.toHaveBeenCalled();
  });

  it("rejects an invalid signature without touching payment state", async () => {
    const response = await postEvent(makeEvent(), "invalid-signature");

    expect(response.status).toBe(400);
    expect(response.body.error.code).toBe("STRIPE_WEBHOOK_SIGNATURE_INVALID");
    expect(prismaMock.$transaction).not.toHaveBeenCalled();
  });

  it("rejects requests without a signature or raw JSON body", async () => {
    const missingSignature = await request(app)
      .post("/api/v1/webhooks/stripe")
      .set("Content-Type", "application/json")
      .send(JSON.stringify(makeEvent()));
    const wrongContentType = await request(app)
      .post("/api/v1/webhooks/stripe")
      .set("Content-Type", "text/plain")
      .set("stripe-signature", "valid-signature")
      .send(JSON.stringify(makeEvent()));

    expect(missingSignature.status).toBe(400);
    expect(wrongContentType.status).toBe(400);
    expect(prismaMock.$transaction).not.toHaveBeenCalled();
    expect(stripeMock.constructWebhookEvent).not.toHaveBeenCalled();
  });

  it("acknowledges duplicate delivery without reapplying payment changes", async () => {
    transactionMock.stripeWebhookEvent.findUnique.mockResolvedValue({
      id: "stored",
    });

    const response = await postEvent();

    expect(response.status).toBe(200);
    expect(transactionMock.payment.findUnique).not.toHaveBeenCalled();
    expect(transactionMock.payment.updateMany).not.toHaveBeenCalled();
  });

  it("acknowledges a duplicate event rejected by the database uniqueness constraint", async () => {
    transactionMock.stripeWebhookEvent.create.mockRejectedValue({
      code: "P2002",
      meta: { target: ["stripeEventId"] },
    });

    const response = await postEvent();

    expect(response.status).toBe(200);
    expect(transactionMock.payment.updateMany).not.toHaveBeenCalled();
  });

  it("does not regress a paid payment when a stale failure event arrives", async () => {
    transactionMock.payment.findUnique.mockResolvedValue(
      makePayment({ paymentStatus: "PAID" }),
    );

    const response = await postEvent(
      makeEvent({ type: "payment_intent.payment_failed" }),
    );

    expect(response.status).toBe(200);
    expect(transactionMock.payment.updateMany).toHaveBeenCalledWith({
      where: { id: PAYMENT_ID, paymentStatus: "PENDING" },
      data: { paymentStatus: "FAILED" },
    });
  });

  it("does not mark a second payment for a rental as paid", async () => {
    const otherPaymentId = "9a7ef62d-85ad-4a2d-beda-03def0636901";
    transactionMock.payment.findUnique.mockResolvedValue(
      makePayment({ id: PAYMENT_ID }),
    );
    transactionMock.payment.findFirst.mockResolvedValue({
      id: otherPaymentId,
    });
    const log = vi.spyOn(console, "error").mockImplementation(() => {});

    const response = await postEvent();

    expect(response.status).toBe(200);
    expect(transactionMock.payment.updateMany).not.toHaveBeenCalled();
    expect(log).toHaveBeenCalledWith(
      expect.stringContaining("another successful payment"),
      expect.objectContaining({ rentalId: RENTAL_ID }),
    );
    log.mockRestore();
  });

  it("returns a safe error for unknown PaymentIntent IDs", async () => {
    transactionMock.payment.findUnique.mockResolvedValue(null);
    const log = vi.spyOn(console, "warn").mockImplementation(() => {});

    const response = await postEvent();

    expect(response.status).toBe(404);
    expect(response.body.error.code).toBe("UNKNOWN_PAYMENT_INTENT");
    expect(response.text).not.toContain(PAYMENT_INTENT_ID);
    expect(log).toHaveBeenCalled();
    log.mockRestore();
  });

  it("returns a safe retryable error when persistence fails", async () => {
    prismaMock.$transaction.mockRejectedValue(new Error("database detail"));
    const log = vi.spyOn(console, "error").mockImplementation(() => {});

    const response = await postEvent();

    expect(response.status).toBe(503);
    expect(response.body.error.code).toBe("INTERNAL_ERROR");
    expect(response.text).not.toContain("database detail");
    expect(log).toHaveBeenCalled();
    log.mockRestore();
  });
});
