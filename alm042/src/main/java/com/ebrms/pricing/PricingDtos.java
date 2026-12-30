package com.ebrms.pricing;

import com.ebrms.user.User;
import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.Digits;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Pattern;
import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.List;

public final class PricingDtos {

    private PricingDtos() {
    }

    public record PricingRequest(
            @NotNull @DecimalMin(value = "0.01") @Digits(integer = 8, fraction = 2) BigDecimal basePrice,
            @NotNull @Min(1) Integer baseDurationSeconds,
            @NotNull @DecimalMin(value = "0.00") @Digits(integer = 8, fraction = 2) BigDecimal minimumCharge,
            @NotNull Boolean minimumChargeEnabled,
            @NotBlank @Pattern(regexp = "^CNY$", message = "only CNY is supported") String currency,
            @NotBlank @Pattern(regexp = "^HALF_UP$", message = "only HALF_UP is supported") String roundingMode) {
    }

    public record UserSummary(Long id, String username, String fullName) {

        public static UserSummary from(User user) {
            return new UserSummary(user.getId(), user.getUsername(), user.getFullName());
        }
    }

    public record PricingResponse(
            Long id,
            BigDecimal basePrice,
            Integer baseDurationSeconds,
            BigDecimal minimumCharge,
            Boolean minimumChargeEnabled,
            String currency,
            String currencyLabel,
            String roundingMode,
            Boolean active,
            LocalDateTime effectiveFrom,
            LocalDateTime effectiveTo,
            UserSummary createdBy,
            LocalDateTime createdAt) {

        public static PricingResponse from(PricingConfig config) {
            return new PricingResponse(
                    config.getId(),
                    config.getBasePrice(),
                    config.getBaseDurationSeconds(),
                    config.getMinimumCharge(),
                    config.getMinimumChargeEnabled(),
                    config.getCurrency(),
                    "RMB",
                    config.getRoundingMode(),
                    config.getActive(),
                    config.getEffectiveFrom(),
                    config.getEffectiveTo(),
                    UserSummary.from(config.getCreatedBy()),
                    config.getCreatedAt());
        }
    }

    public record PricingHistoryResponse(List<PricingResponse> items, int page, int size, long totalItems) {
    }
}
