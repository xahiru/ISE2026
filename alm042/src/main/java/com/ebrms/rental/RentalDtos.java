package com.ebrms.rental;

import com.ebrms.payment.Payment;
import jakarta.validation.constraints.NotNull;
import java.math.BigDecimal;
import java.time.LocalDateTime;

public final class RentalDtos {

    private RentalDtos() {
    }

    public record StartRentalRequest(@NotNull Long bicycleId) {
    }

    public record ReturnRentalRequest(@NotNull Long returnStationId) {
    }

    public record RentalResponse(
            Long id,
            Long customerId,
            String customerUsername,
            Long bicycleId,
            String bicycleCode,
            Long startStationId,
            String startStationName,
            Long endStationId,
            String endStationName,
            LocalDateTime startTime,
            LocalDateTime endTime,
            Integer durationMinutes,
            String status,
            BigDecimal totalFee,
            Long pricingConfigId,
            BigDecimal pricingBasePrice,
            Integer pricingBaseDurationSeconds,
            BigDecimal pricingMinimumCharge,
            Boolean pricingMinimumChargeEnabled,
            String pricingCurrency,
            String pricingRoundingMode,
            LocalDateTime pricingEffectiveFrom) {

        public static RentalResponse from(Rental rental) {
            return new RentalResponse(
                    rental.getId(),
                    rental.getCustomer().getId(),
                    rental.getCustomer().getUsername(),
                    rental.getBicycle().getId(),
                    rental.getBicycle().getCode(),
                    rental.getStartStation().getId(),
                    rental.getStartStation().getName(),
                    rental.getEndStation() == null ? null : rental.getEndStation().getId(),
                    rental.getEndStation() == null ? null : rental.getEndStation().getName(),
                    rental.getStartTime(),
                    rental.getEndTime(),
                    rental.getDurationMinutes(),
                    rental.getStatus().name(),
                    rental.getTotalFee(),
                    rental.getPricingConfig().getId(),
                    rental.getPricingBasePrice(),
                    rental.getPricingBaseDurationSeconds(),
                    rental.getPricingMinimumCharge(),
                    rental.getPricingMinimumChargeEnabled(),
                    rental.getPricingCurrency(),
                    rental.getPricingRoundingMode(),
                    rental.getPricingEffectiveFrom());
        }
    }

    public record ReturnResponse(
            Long rentalId,
            Long endStationId,
            LocalDateTime endTime,
            Integer durationMinutes,
            BigDecimal totalFee,
            String currency,
            String currencyLabel,
            PaymentSummary payment) {
    }

    public record PaymentSummary(
            Long id,
            String status,
            String method,
            BigDecimal amount,
            LocalDateTime paidAt) {

        public static PaymentSummary from(Payment payment) {
            return new PaymentSummary(
                    payment.getId(),
                    payment.getStatus().name(),
                    payment.getMethod().name(),
                    payment.getAmount(),
                    payment.getPaidAt());
        }
    }

    public record PaymentResponse(
            Long id,
            Long rentalId,
            Long customerId,
            String customerUsername,
            BigDecimal amount,
            String currency,
            String currencyLabel,
            String method,
            String status,
            LocalDateTime paidAt,
            LocalDateTime createdAt) {

        public static PaymentResponse from(Payment payment) {
            return new PaymentResponse(
                    payment.getId(),
                    payment.getRental().getId(),
                    payment.getCustomer().getId(),
                    payment.getCustomer().getUsername(),
                    payment.getAmount(),
                    "CNY",
                    "RMB",
                    payment.getMethod().name(),
                    payment.getStatus().name(),
                    payment.getPaidAt(),
                    payment.getCreatedAt());
        }
    }
}
