import { afterAll, beforeAll, describe, expect, it, vi } from "vitest";
import { randomUUID } from "node:crypto";
import request from "supertest";
import { createQrToken } from "../../src/utils/qrToken.js";
import {
  createTestUser,
  disconnectIntegrationContext,
  getIntegrationContext,
  integrationEnabled,
} from "./helpers.js";

const stripeMock = vi.hoisted(() => ({
  constructWebhookEvent: vi.fn(),
  createPaymentIntent: vi.fn(),
  retrievePaymentIntent: vi.fn(),
}));

vi.mock("../../src/config/stripe.js", () => ({
  constructStripeWebhookEvent: stripeMock.constructWebhookEvent,
  createStripePaymentIntent: stripeMock.createPaymentIntent,
  retrieveStripePaymentIntent: stripeMock.retrievePaymentIntent,
  stripeClientSettings: {
    publishableKey: "pk_test_integration_placeholder",
    currency: "cny",
  },
}));

describe.skipIf(!integrationEnabled)(
  "PostgreSQL rental and payment integration",
  () => {
    let context;
    let customer;
    let station;
    let bicycle;
    let pricing;
    let rentalId;
    let token;
    const qrToken = createQrToken();
    const stripeIntents = new Map();
    const webhookEventIds = [];

    beforeAll(async () => {
      stripeMock.constructWebhookEvent.mockImplementation((rawBody) =>
        JSON.parse(rawBody.toString()),
      );
      stripeMock.createPaymentIntent.mockImplementation(
        async (params) => {
          const paymentIntentId = `pi_${params.metadata.ebrs_payment_id
            .replaceAll("-", "")}`;
          const paymentIntent = {
            id: paymentIntentId,
            client_secret: `${paymentIntentId}_secret_test`,
            amount: params.amount,
            currency: params.currency,
            metadata: params.metadata,
          };
          stripeIntents.set(paymentIntentId, paymentIntent);
          return paymentIntent;
        },
      );
      stripeMock.retrievePaymentIntent.mockImplementation(
        async (paymentIntentId) => stripeIntents.get(paymentIntentId),
      );
      context = await getIntegrationContext();
      customer = await createTestUser(context.prisma);
      station = await context.prisma.station.create({
        data: {
          name: "Integration Rental Station",
          address: "Test Avenue",
        },
      });
      bicycle = await context.prisma.bicycle.create({
        data: {
          bicycleCode: `IT-${randomUUID().slice(0, 8)}`,
          qrTokenHash: qrToken.tokenHash,
          batteryLevel: 90,
          stationId: station.id,
        },
      });
      pricing = await context.prisma.pricing.create({
        data: {
          unlockFee: "1.00",
          pricePerMinute: "0.1000",
          maximumDailyFee: "20.00",
        },
      });

      const login = await request(context.app)
        .post("/api/v1/auth/login")
        .send({ email: customer.user.email, password: customer.password });
      if (login.status !== 200) {
        throw new Error(`Integration customer login failed with HTTP ${login.status}`);
      }
      token = login.body.data.token;
    });

    afterAll(async () => {
      if (webhookEventIds.length > 0) {
        await context.prisma.stripeWebhookEvent.deleteMany({
          where: { stripeEventId: { in: webhookEventIds } },
        });
      }
      if (context) {
        const rentals = customer
          ? await context.prisma.rental.findMany({
              where: { userId: customer.user.id },
              select: { id: true },
            })
          : [];
        const rentalIds = rentals.map((rental) => rental.id);
        if (rentalIds.length > 0) {
          await context.prisma.payment.deleteMany({
            where: { rentalId: { in: rentalIds } },
          });
        }
        if (customer) {
          await context.prisma.rental.deleteMany({
            where: { userId: customer.user.id },
          });
        }
        if (bicycle) {
          await context.prisma.bicycle.deleteMany({
            where: { id: bicycle.id },
          });
        }
        if (station) {
          await context.prisma.station.deleteMany({
            where: { id: station.id },
          });
        }
        if (pricing) {
          await context.prisma.pricing.deleteMany({
            where: { id: pricing.id },
          });
        }
        if (customer) {
          await context.prisma.user.deleteMany({
            where: { id: customer.user.id },
          });
        }
      }
      await disconnectIntegrationContext();
    });

    it("completes a rental, creates an intent, and processes verified webhook events", async () => {
      const unauthenticated = await request(context.app).get(
        "/api/v1/rentals/active",
      );
      expect(unauthenticated.status).toBe(401);

      const auth = { Authorization: `Bearer ${token}` };
      const qrCode = `ebrs://bicycle/${qrToken.token}`;
      const scan = await request(context.app)
        .post("/api/v1/rentals/scan")
        .set(auth)
        .send({ qrCode });
      expect(scan.status).toBe(200);
      expect(scan.body.data.canStartRental).toBe(true);

      const start = await request(context.app)
        .post("/api/v1/rentals/start")
        .set(auth)
        .send({ qrCode });
      rentalId = start.body.data?.rental?.id;
      expect(start.status).toBe(201);
      expect(start.body.data.rental.status).toBe("ACTIVE");

      const activeRental = await request(context.app)
        .get("/api/v1/rentals/active")
        .set(auth);
      expect(activeRental.status).toBe(200);
      expect(activeRental.body.data.rental.id).toBe(rentalId);

      const completed = await request(context.app)
        .post(`/api/v1/rentals/${rentalId}/end`)
        .set(auth);
      expect(completed.status).toBe(200);
      expect(completed.body.data.rental.status).toBe("COMPLETED");
      expect(completed.body.data.payment.paymentStatus).toBe("PENDING");

      const payment = await request(context.app)
        .post(`/api/v1/payments/${rentalId}/intent`)
        .set(auth)
        .send({});
      expect(payment.status).toBe(200);
      expect(payment.body.data.paymentId).toBeTruthy();
      expect(payment.body.data.clientSecret).toBeTruthy();
      expect(payment.body.data.currency).toBe("cny");
      expect(payment.body.data.status).toBe("PENDING");
      expect(payment.body.data.amount).toBe(completed.body.data.rental.totalFee);

      const repeatedPayment = await request(context.app)
        .post(`/api/v1/payments/${rentalId}/intent`)
        .set(auth)
        .send({});
      expect(repeatedPayment.status).toBe(200);
      expect(repeatedPayment.body.data.clientSecret).toBe(
        payment.body.data.clientSecret,
      );
      expect(stripeMock.createPaymentIntent).toHaveBeenCalledTimes(1);
      expect(stripeMock.retrievePaymentIntent).toHaveBeenCalledTimes(1);

      const [storedRental, storedBicycle, storedPayments] = await Promise.all([
        context.prisma.rental.findUnique({ where: { id: rentalId } }),
        context.prisma.bicycle.findUnique({ where: { id: bicycle.id } }),
        context.prisma.payment.findMany({ where: { rentalId } }),
      ]);
      expect(storedRental.status).toBe("COMPLETED");
      expect(Number(storedRental.totalFee)).toBeGreaterThan(0);
      expect(storedBicycle.status).toBe("AVAILABLE");
      expect(storedPayments).toHaveLength(1);
      expect(storedPayments[0].paymentStatus).toBe("PENDING");
      expect(storedPayments[0].paymentMethod).toBe("STRIPE");
      expect(storedPayments[0].currency.trim()).toBe("cny");
      expect(storedPayments[0].stripePaymentIntentId).toBeTruthy();
      expect(storedPayments[0].rentalId).toBe(rentalId);

      const failedBeforeSuccessEvent = {
        id: `evt_${randomUUID().replaceAll("-", "")}`,
        type: "payment_intent.payment_failed",
        created: 1_767_000_000,
        data: { object: { id: storedPayments[0].stripePaymentIntentId } },
      };
      const succeededEvent = {
        ...failedBeforeSuccessEvent,
        id: `evt_${randomUUID().replaceAll("-", "")}`,
        type: "payment_intent.succeeded",
        created: failedBeforeSuccessEvent.created + 1,
      };
      const staleFailureEvent = {
        ...succeededEvent,
        id: `evt_${randomUUID().replaceAll("-", "")}`,
        type: "payment_intent.payment_failed",
        created: succeededEvent.created - 1,
      };
      webhookEventIds.push(
        failedBeforeSuccessEvent.id,
        succeededEvent.id,
        staleFailureEvent.id,
      );

      const deliverWebhook = (event) =>
        request(context.app)
          .post("/api/v1/webhooks/stripe")
          .set("Content-Type", "application/json")
          .set("stripe-signature", "integration-signature")
          .send(JSON.stringify(event));

      const failed = await deliverWebhook(failedBeforeSuccessEvent);
      const paymentAfterFailure = await context.prisma.payment.findUnique({
        where: { id: storedPayments[0].id },
      });
      expect(failed.status).toBe(200);
      expect(paymentAfterFailure.paymentStatus).toBe("FAILED");

      const succeeded = await deliverWebhook(succeededEvent);
      const duplicate = await deliverWebhook(succeededEvent);
      const staleFailure = await deliverWebhook(staleFailureEvent);
      expect(succeeded.status).toBe(200);
      expect(duplicate.status).toBe(200);
      expect(staleFailure.status).toBe(200);

      const [paidPayment, persistedEvents, completedRental, availableBicycle] =
        await Promise.all([
          context.prisma.payment.findUnique({
            where: { id: storedPayments[0].id },
          }),
          context.prisma.stripeWebhookEvent.findMany({
            where: { stripeEventId: { in: webhookEventIds } },
          }),
          context.prisma.rental.findUnique({ where: { id: rentalId } }),
          context.prisma.bicycle.findUnique({ where: { id: bicycle.id } }),
        ]);
      expect(paidPayment.paymentStatus).toBe("PAID");
      expect(paidPayment.paidAt).toEqual(
        new Date(succeededEvent.created * 1000),
      );
      expect(completedRental.status).toBe("COMPLETED");
      expect(availableBicycle.status).toBe("AVAILABLE");
      expect(persistedEvents).toHaveLength(3);
    }, 30_000);
  },
);
