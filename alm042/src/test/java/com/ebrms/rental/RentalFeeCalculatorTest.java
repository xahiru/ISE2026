package com.ebrms.rental;

import static org.junit.jupiter.api.Assertions.assertEquals;

import com.ebrms.rental.RentalFeeCalculator.PricingSnapshot;
import java.math.BigDecimal;
import org.junit.jupiter.api.Test;

class RentalFeeCalculatorTest {

    private final RentalFeeCalculator calculator = new RentalFeeCalculator();
    private final PricingSnapshot defaultSnapshot = new PricingSnapshot(
            new BigDecimal("2.00"), 1800, new BigDecimal("2.00"), true);

    @Test
    void oneMinuteUsesMinimumCharge() {
        assertEquals(new BigDecimal("2.00"), calculator.calculate(60, defaultSnapshot));
    }

    @Test
    void thirtyMinutesEqualsTwo() {
        assertEquals(new BigDecimal("2.00"), calculator.calculate(1800, defaultSnapshot));
    }

    @Test
    void thirtyOneMinutesRoundsHalfUp() {
        assertEquals(new BigDecimal("2.07"), calculator.calculate(1860, defaultSnapshot));
    }

    @Test
    void sixtyMinutesEqualsFour() {
        assertEquals(new BigDecimal("4.00"), calculator.calculate(3600, defaultSnapshot));
    }

    @Test
    void seventyMinutesEqualsFourPointSixSeven() {
        assertEquals(new BigDecimal("4.67"), calculator.calculate(4200, defaultSnapshot));
    }

    @Test
    void ninetyMinutesEqualsSix() {
        assertEquals(new BigDecimal("6.00"), calculator.calculate(5400, defaultSnapshot));
    }

    @Test
    void ninetyOneMinutesRoundsHalfUp() {
        assertEquals(new BigDecimal("6.07"), calculator.calculate(5460, defaultSnapshot));
    }

    @Test
    void disablingMinimumChargeAllowsFractionalFee() {
        PricingSnapshot noMinimum = new PricingSnapshot(
                new BigDecimal("2.00"), 1800, new BigDecimal("2.00"), false);
        assertEquals(new BigDecimal("0.07"), calculator.calculate(60, noMinimum));
    }
}
