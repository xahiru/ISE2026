import { z } from "zod";

function decimalSchema(scale, maxIntegerDigits) {
  const pattern = new RegExp(
    `^\\d+(?:\\.\\d{1,${scale}})?$`,
  );

  return z.preprocess(
    (value) => {
      if (typeof value === "number" && Number.isFinite(value)) {
        return String(value);
      }
      return typeof value === "string" ? value.trim() : value;
    },
    z
      .string()
      .regex(pattern, `Value must be a non-negative decimal with at most ${scale} decimal places`)
      .refine(
        (value) => value.split(".")[0].replace(/^0+(?=\d)/, "").length <= maxIntegerDigits,
        "Value exceeds the maximum supported amount",
      )
      .transform((value) => {
        const [whole, fraction = ""] = value.split(".");
        return `${whole}.${fraction.padEnd(scale, "0")}`;
      }),
  );
}

export const updatePricingSchema = z
  .object({
    unlockFee: decimalSchema(2, 8),
    pricePerMinute: decimalSchema(4, 6),
    maximumDailyFee: decimalSchema(2, 8).nullable(),
  })
  .strict();
