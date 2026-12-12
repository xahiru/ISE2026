import { randomUUID } from "node:crypto";
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import {
  createTestUser,
  disconnectIntegrationContext,
  getIntegrationContext,
  integrationEnabled,
} from "./helpers.js";

describe.skipIf(!integrationEnabled)("Stripe payment schema integration", () => {
  let context;
  let user;
  let station;
  let bicycle;
  const rentalIds = [];
  const stripeEventIds = [];

  beforeAll(async () => {
    context = await getIntegrationContext();
    const createdUser = await createTestUser(context.prisma);
    user = createdUser.user;
    station = await context.prisma.station.create({
      data: {
        name: "Stripe Schema Test Station",
        address: "Test Avenue",
      },
    });
    bicycle = await context.prisma.bicycle.create({
      data: {
        bicycleCode: `ST-${randomUUID().slice(0, 8)}`,
        qrTokenHash: randomUUID().replaceAll("-", "").padEnd(64, "0"),
        batteryLevel: 90,
        stationId: station.id,
      },
    });
  });

  afterAll(async () => {
    if (context) {
      if (stripeEventIds.length > 0) {
        await context.prisma.stripeWebhookEvent.deleteMany({
          where: { stripeEventId: { in: stripeEventIds } },
        });
      }
      if (rentalIds.length > 0) {
        await context.prisma.payment.deleteMany({
          where: { rentalId: { in: rentalIds } },
        });
        await context.prisma.rental.deleteMany({
          where: { id: { in: rentalIds } },
        });
      }
      if (bicycle) {
        await context.prisma.bicycle.delete({ where: { id: bicycle.id } });
      }
      if (station) {
        await context.prisma.station.delete({ where: { id: station.id } });
      }
      if (user) {
        await context.prisma.user.delete({ where: { id: user.id } });
      }
    }
    await disconnectIntegrationContext();
  });

  async function createCompletedRental() {
    const endTime = new Date();
    const rental = await context.prisma.rental.create({
      data: {
        userId: user.id,
        bicycleId: bicycle.id,
        startTime: new Date(endTime.getTime() - 60_000),
        endTime,
        durationMinutes: 1,
        totalFee: "12.50",
        unlockFee: "1.00",
        pricePerMinute: "0.1000",
        status: "COMPLETED",
      },
    });
    rentalIds.push(rental.id);
    return rental;
  }

  it("defaults payment currency to CNY and enforces unique PaymentIntent IDs", async () => {
    const firstRental = await createCompletedRental();
    const secondRental = await createCompletedRental();
    const stripePaymentIntentId = `pi_test_${randomUUID().replaceAll("-", "")}`;

    const payment = await context.prisma.payment.create({
      data: {
        rentalId: firstRental.id,
        amount: "12.50",
        paymentMethod: "STRIPE",
        stripePaymentIntentId,
      },
    });

    expect(payment.currency.trim()).toBe("cny");
    await expect(
      context.prisma.payment.create({
        data: {
          rentalId: secondRental.id,
          amount: "12.50",
          paymentMethod: "STRIPE",
          paymentStatus: "FAILED",
          stripePaymentIntentId,
        },
      }),
    ).rejects.toMatchObject({ code: "P2002" });
  });

  it("allows only one pending and one successful payment per rental", async () => {
    const pendingRental = await createCompletedRental();
    await context.prisma.payment.create({
      data: {
        rentalId: pendingRental.id,
        amount: "12.50",
        paymentMethod: "STRIPE",
      },
    });
    await expect(
      context.prisma.payment.create({
        data: {
          rentalId: pendingRental.id,
          amount: "12.50",
          paymentMethod: "STRIPE",
        },
      }),
    ).rejects.toMatchObject({ code: "P2002" });

    const paidRental = await createCompletedRental();
    await context.prisma.payment.create({
      data: {
        rentalId: paidRental.id,
        amount: "12.50",
        paymentMethod: "STRIPE",
        paymentStatus: "PAID",
        paidAt: new Date(),
      },
    });
    await expect(
      context.prisma.payment.create({
        data: {
          rentalId: paidRental.id,
          amount: "12.50",
          paymentMethod: "STRIPE",
          paymentStatus: "PAID",
          paidAt: new Date(),
        },
      }),
    ).rejects.toMatchObject({ code: "P2002" });
  });

  it("enforces idempotent storage of Stripe webhook event IDs", async () => {
    const stripeEventId = `evt_test_${randomUUID().replaceAll("-", "")}`;
    stripeEventIds.push(stripeEventId);

    await context.prisma.stripeWebhookEvent.create({
      data: {
        stripeEventId,
        eventType: "payment_intent.succeeded",
      },
    });
    await expect(
      context.prisma.stripeWebhookEvent.create({
        data: {
          stripeEventId,
          eventType: "payment_intent.succeeded",
        },
      }),
    ).rejects.toMatchObject({ code: "P2002" });
  });
});
