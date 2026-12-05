import "dotenv/config";
import { randomBytes, createHash } from "node:crypto";
import bcrypt from "bcryptjs";
import { z } from "zod";
import { prisma } from "../src/config/database.js";

const seedConfigSchema = z.object({
  ADMIN_NAME: z.string().trim().min(1).max(120),
  ADMIN_EMAIL: z.string().trim().email().transform((email) => email.toLowerCase()),
  ADMIN_PASSWORD: z
    .string()
    .min(12)
    .refine(
      (password) => !password.includes("replace-with"),
      "ADMIN_PASSWORD must be replaced with a local password",
    ),
});

const seedConfig = seedConfigSchema.safeParse(process.env);

if (!seedConfig.success) {
  const details = seedConfig.error.issues
    .map((issue) => `${issue.path.join(".")}: ${issue.message}`)
    .join("; ");
  throw new Error(`Invalid seed configuration: ${details}`);
}

const adminPasswordHash = await bcrypt.hash(seedConfig.data.ADMIN_PASSWORD, 12);
const stationId = "00000000-0000-4000-8000-000000000001";

try {
  await prisma.$transaction(async (transaction) => {
    await transaction.user.upsert({
      where: { email: seedConfig.data.ADMIN_EMAIL },
      create: {
        name: seedConfig.data.ADMIN_NAME,
        email: seedConfig.data.ADMIN_EMAIL,
        passwordHash: adminPasswordHash,
        role: "ADMIN",
      },
      update: {
        name: seedConfig.data.ADMIN_NAME,
        passwordHash: adminPasswordHash,
        role: "ADMIN",
      },
    });

    await transaction.station.upsert({
      where: { id: stationId },
      create: {
        id: stationId,
        name: "University Station",
        address: "University campus",
      },
      update: {},
    });

    await transaction.bicycle.upsert({
      where: { bicycleCode: "EB-001" },
      create: {
        bicycleCode: "EB-001",
        qrTokenHash: createHash("sha256")
          .update(randomBytes(32).toString("hex"))
          .digest("hex"),
        batteryLevel: 100,
        stationId,
      },
      update: {},
    });

    const activePricing = await transaction.pricing.findFirst({
      where: { isActive: true },
    });

    if (!activePricing) {
      await transaction.pricing.create({
        data: {
          unlockFee: "1.00",
          pricePerMinute: "0.1000",
          maximumDailyFee: "20.00",
        },
      });
    }
  });

  console.log("Development seed completed.");
} finally {
  await prisma.$disconnect();
}
