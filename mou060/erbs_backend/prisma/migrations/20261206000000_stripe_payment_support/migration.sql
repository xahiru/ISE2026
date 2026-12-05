-- AlterEnum
ALTER TYPE "PaymentStatus" ADD VALUE 'CANCELLED';

-- AlterEnum
ALTER TYPE "PaymentMethod" ADD VALUE 'STRIPE';

-- AlterTable
ALTER TABLE "Payment" ADD COLUMN "currency" CHAR(3) NOT NULL DEFAULT 'cny',
ADD COLUMN "stripePaymentIntentId" VARCHAR(255);

-- CreateTable
CREATE TABLE "StripeWebhookEvent" (
    "id" UUID NOT NULL,
    "stripeEventId" VARCHAR(255) NOT NULL,
    "eventType" VARCHAR(100) NOT NULL,
    "processedAt" TIMESTAMPTZ(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "createdAt" TIMESTAMPTZ(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "StripeWebhookEvent_pkey" PRIMARY KEY ("id")
);

-- CreateIndex
CREATE UNIQUE INDEX "StripeWebhookEvent_stripeEventId_key"
    ON "StripeWebhookEvent"("stripeEventId");

-- CreateIndex
CREATE INDEX "StripeWebhookEvent_createdAt_idx"
    ON "StripeWebhookEvent"("createdAt");

-- CreateIndex
CREATE UNIQUE INDEX "Payment_stripePaymentIntentId_key"
    ON "Payment"("stripePaymentIntentId");

-- PostgreSQL partial indexes enforce attempt uniqueness that Prisma schema syntax cannot express.
CREATE UNIQUE INDEX "Payment_one_pending_per_rental_key"
    ON "Payment"("rentalId")
    WHERE "paymentStatus" = 'PENDING';

CREATE UNIQUE INDEX "Payment_one_paid_per_rental_key"
    ON "Payment"("rentalId")
    WHERE "paymentStatus" = 'PAID';

ALTER TABLE "Payment"
    ADD CONSTRAINT "Payment_currency_lowercase"
    CHECK ("currency" = lower("currency"));
