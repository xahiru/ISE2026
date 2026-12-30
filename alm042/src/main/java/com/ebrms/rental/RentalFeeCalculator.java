package com.ebrms.rental;

import java.math.BigDecimal;
import java.math.RoundingMode;
import org.springframework.stereotype.Component;

@Component
public class RentalFeeCalculator {

    public BigDecimal calculate(long durationSeconds, PricingSnapshot snapshot) {
        if (durationSeconds < 0) {
            throw new IllegalArgumentException("durationSeconds must not be negative");
        }
        BigDecimal proportional = snapshot.basePrice()
                .multiply(BigDecimal.valueOf(durationSeconds))
                .divide(BigDecimal.valueOf(snapshot.baseDurationSeconds()), 6, RoundingMode.HALF_UP)
                .setScale(2, RoundingMode.HALF_UP);
        BigDecimal fee = snapshot.minimumChargeEnabled()
                ? proportional.max(snapshot.minimumCharge())
                : proportional;
        return fee.setScale(2, RoundingMode.HALF_UP);
    }

    public int durationMinutes(long durationSeconds) {
        return (int) Math.max(1, (durationSeconds + 59) / 60);
    }

    public record PricingSnapshot(
            BigDecimal basePrice,
            int baseDurationSeconds,
            BigDecimal minimumCharge,
            boolean minimumChargeEnabled) {
    }
}
