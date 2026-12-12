-- CreateSchema
CREATE SCHEMA IF NOT EXISTS "public";

-- CreateEnum
CREATE TYPE "UserRole" AS ENUM ('CUSTOMER', 'ADMIN');

-- CreateEnum
CREATE TYPE "BicycleStatus" AS ENUM ('AVAILABLE', 'RENTED', 'MAINTENANCE', 'RETIRED');

-- CreateEnum
CREATE TYPE "RentalStatus" AS ENUM ('ACTIVE', 'COMPLETED', 'CANCELLED');

-- CreateEnum
CREATE TYPE "PaymentStatus" AS ENUM ('PENDING', 'PAID', 'FAILED');

-- CreateEnum
CREATE TYPE "PaymentMethod" AS ENUM ('SIMULATED');

-- CreateTable
CREATE TABLE "User" (
    "id" UUID NOT NULL,
    "name" VARCHAR(120) NOT NULL,
    "email" VARCHAR(320) NOT NULL,
    "passwordHash" VARCHAR(100) NOT NULL,
    "role" "UserRole" NOT NULL DEFAULT 'CUSTOMER',
    "createdAt" TIMESTAMPTZ(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" TIMESTAMPTZ(3) NOT NULL,

    CONSTRAINT "User_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "Station" (
    "id" UUID NOT NULL,
    "name" VARCHAR(120) NOT NULL,
    "address" VARCHAR(500) NOT NULL,
    "latitude" DECIMAL(9,6),
    "longitude" DECIMAL(9,6),
    "createdAt" TIMESTAMPTZ(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" TIMESTAMPTZ(3) NOT NULL,

    CONSTRAINT "Station_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "Bicycle" (
    "id" UUID NOT NULL,
    "bicycleCode" VARCHAR(32) NOT NULL,
    "qrTokenHash" CHAR(64) NOT NULL,
    "batteryLevel" INTEGER NOT NULL,
    "status" "BicycleStatus" NOT NULL DEFAULT 'AVAILABLE',
    "stationId" UUID NOT NULL,
    "createdAt" TIMESTAMPTZ(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" TIMESTAMPTZ(3) NOT NULL,

    CONSTRAINT "Bicycle_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "Rental" (
    "id" UUID NOT NULL,
    "userId" UUID NOT NULL,
    "bicycleId" UUID NOT NULL,
    "startTime" TIMESTAMPTZ(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "endTime" TIMESTAMPTZ(3),
    "durationMinutes" INTEGER,
    "totalFee" DECIMAL(10,2),
    "unlockFee" DECIMAL(10,2) NOT NULL,
    "pricePerMinute" DECIMAL(10,4) NOT NULL,
    "maximumDailyFee" DECIMAL(10,2),
    "status" "RentalStatus" NOT NULL DEFAULT 'ACTIVE',
    "createdAt" TIMESTAMPTZ(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" TIMESTAMPTZ(3) NOT NULL,

    CONSTRAINT "Rental_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "Payment" (
    "id" UUID NOT NULL,
    "rentalId" UUID NOT NULL,
    "amount" DECIMAL(10,2) NOT NULL,
    "paymentMethod" "PaymentMethod" NOT NULL DEFAULT 'SIMULATED',
    "paymentStatus" "PaymentStatus" NOT NULL DEFAULT 'PENDING',
    "paidAt" TIMESTAMPTZ(3),
    "createdAt" TIMESTAMPTZ(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" TIMESTAMPTZ(3) NOT NULL,

    CONSTRAINT "Payment_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "Pricing" (
    "id" UUID NOT NULL,
    "unlockFee" DECIMAL(10,2) NOT NULL,
    "pricePerMinute" DECIMAL(10,4) NOT NULL,
    "maximumDailyFee" DECIMAL(10,2),
    "isActive" BOOLEAN NOT NULL DEFAULT true,
    "createdAt" TIMESTAMPTZ(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" TIMESTAMPTZ(3) NOT NULL,

    CONSTRAINT "Pricing_pkey" PRIMARY KEY ("id")
);

-- CreateIndex
CREATE UNIQUE INDEX "User_email_key" ON "User"("email");

-- CreateIndex
CREATE INDEX "User_role_idx" ON "User"("role");

-- CreateIndex
CREATE INDEX "Station_name_idx" ON "Station"("name");

-- CreateIndex
CREATE UNIQUE INDEX "Bicycle_bicycleCode_key" ON "Bicycle"("bicycleCode");

-- CreateIndex
CREATE UNIQUE INDEX "Bicycle_qrTokenHash_key" ON "Bicycle"("qrTokenHash");

-- CreateIndex
CREATE INDEX "Bicycle_status_stationId_idx" ON "Bicycle"("status", "stationId");

-- CreateIndex
CREATE INDEX "Rental_userId_status_idx" ON "Rental"("userId", "status");

-- CreateIndex
CREATE INDEX "Rental_bicycleId_status_idx" ON "Rental"("bicycleId", "status");

-- CreateIndex
CREATE INDEX "Rental_startTime_idx" ON "Rental"("startTime");

-- CreateIndex
CREATE INDEX "Payment_rentalId_createdAt_idx" ON "Payment"("rentalId", "createdAt");

-- CreateIndex
CREATE INDEX "Payment_paymentStatus_createdAt_idx" ON "Payment"("paymentStatus", "createdAt");

-- CreateIndex
CREATE INDEX "Pricing_isActive_createdAt_idx" ON "Pricing"("isActive", "createdAt");

-- AddForeignKey
ALTER TABLE "Bicycle" ADD CONSTRAINT "Bicycle_stationId_fkey" FOREIGN KEY ("stationId") REFERENCES "Station"("id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "Rental" ADD CONSTRAINT "Rental_userId_fkey" FOREIGN KEY ("userId") REFERENCES "User"("id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "Rental" ADD CONSTRAINT "Rental_bicycleId_fkey" FOREIGN KEY ("bicycleId") REFERENCES "Bicycle"("id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "Payment" ADD CONSTRAINT "Payment_rentalId_fkey" FOREIGN KEY ("rentalId") REFERENCES "Rental"("id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- PostgreSQL partial indexes enforce active-state uniqueness that Prisma schema syntax cannot express.
CREATE UNIQUE INDEX "Rental_one_active_per_user_key"
    ON "Rental"("userId")
    WHERE "status" = 'ACTIVE';

CREATE UNIQUE INDEX "Rental_one_active_per_bicycle_key"
    ON "Rental"("bicycleId")
    WHERE "status" = 'ACTIVE';

CREATE UNIQUE INDEX "Pricing_one_active_record_key"
    ON "Pricing"("isActive")
    WHERE "isActive" = true;

ALTER TABLE "Bicycle"
    ADD CONSTRAINT "Bicycle_batteryLevel_range"
    CHECK ("batteryLevel" BETWEEN 0 AND 100);

ALTER TABLE "Rental"
    ADD CONSTRAINT "Rental_nonnegative_pricing"
    CHECK (
        "unlockFee" >= 0
        AND "pricePerMinute" >= 0
        AND ("maximumDailyFee" IS NULL OR "maximumDailyFee" >= 0)
    ),
    ADD CONSTRAINT "Rental_completion_fields"
    CHECK (
        "status" <> 'COMPLETED'
        OR (
            "endTime" IS NOT NULL
            AND "durationMinutes" IS NOT NULL
            AND "totalFee" IS NOT NULL
        )
    ),
    ADD CONSTRAINT "Rental_end_after_start"
    CHECK ("endTime" IS NULL OR "endTime" >= "startTime");

ALTER TABLE "Payment"
    ADD CONSTRAINT "Payment_nonnegative_amount"
    CHECK ("amount" >= 0);

ALTER TABLE "Pricing"
    ADD CONSTRAINT "Pricing_nonnegative_values"
    CHECK (
        "unlockFee" >= 0
        AND "pricePerMinute" >= 0
        AND ("maximumDailyFee" IS NULL OR "maximumDailyFee" >= 0)
    );
