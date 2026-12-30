CREATE TYPE "BicycleType" AS ENUM ('classic', 'city', 'premium', 'compact');

ALTER TABLE "Bicycle"
ADD COLUMN "bicycleType" "BicycleType" NOT NULL DEFAULT 'classic';
