package com.ebrms.pricing;

import com.ebrms.user.User;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.PrePersist;
import jakarta.persistence.Table;
import java.math.BigDecimal;
import java.time.LocalDateTime;

@Entity
@Table(name = "pricing_configs")
public class PricingConfig {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "base_price", nullable = false, precision = 10, scale = 2, updatable = false)
    private BigDecimal basePrice;

    @Column(name = "base_duration_seconds", nullable = false, updatable = false)
    private Integer baseDurationSeconds;

    @Column(name = "minimum_charge", nullable = false, precision = 10, scale = 2, updatable = false)
    private BigDecimal minimumCharge;

    @Column(name = "minimum_charge_enabled", nullable = false, updatable = false)
    private Boolean minimumChargeEnabled;

    @Column(nullable = false, length = 3, updatable = false)
    private String currency;

    @Column(name = "rounding_mode", nullable = false, length = 20, updatable = false)
    private String roundingMode;

    @Column(nullable = false)
    private Boolean active;

    /**
     * MySQL generated column used for the single-active unique constraint.
     * It is read-only from the application's point of view.
     */
    @Column(name = "active_marker", insertable = false, updatable = false)
    private Integer activeMarker;

    @Column(name = "effective_from", nullable = false, updatable = false)
    private LocalDateTime effectiveFrom;

    @Column(name = "effective_to")
    private LocalDateTime effectiveTo;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "created_by", nullable = false, updatable = false)
    private User createdBy;

    @Column(name = "created_at", nullable = false, updatable = false)
    private LocalDateTime createdAt;

    @PrePersist
    protected void onCreate() {
        if (createdAt == null) {
            createdAt = LocalDateTime.now();
        }
    }

    public Long getId() {
        return id;
    }

    public BigDecimal getBasePrice() {
        return basePrice;
    }

    public void setBasePrice(BigDecimal basePrice) {
        this.basePrice = basePrice;
    }

    public Integer getBaseDurationSeconds() {
        return baseDurationSeconds;
    }

    public void setBaseDurationSeconds(Integer baseDurationSeconds) {
        this.baseDurationSeconds = baseDurationSeconds;
    }

    public BigDecimal getMinimumCharge() {
        return minimumCharge;
    }

    public void setMinimumCharge(BigDecimal minimumCharge) {
        this.minimumCharge = minimumCharge;
    }

    public Boolean getMinimumChargeEnabled() {
        return minimumChargeEnabled;
    }

    public void setMinimumChargeEnabled(Boolean minimumChargeEnabled) {
        this.minimumChargeEnabled = minimumChargeEnabled;
    }

    public String getCurrency() {
        return currency;
    }

    public void setCurrency(String currency) {
        this.currency = currency;
    }

    public String getRoundingMode() {
        return roundingMode;
    }

    public void setRoundingMode(String roundingMode) {
        this.roundingMode = roundingMode;
    }

    public Boolean getActive() {
        return active;
    }

    public void setActive(Boolean active) {
        this.active = active;
    }

    public Integer getActiveMarker() {
        return activeMarker;
    }

    public LocalDateTime getEffectiveFrom() {
        return effectiveFrom;
    }

    public void setEffectiveFrom(LocalDateTime effectiveFrom) {
        this.effectiveFrom = effectiveFrom;
    }

    public LocalDateTime getEffectiveTo() {
        return effectiveTo;
    }

    public void setEffectiveTo(LocalDateTime effectiveTo) {
        this.effectiveTo = effectiveTo;
    }

    public User getCreatedBy() {
        return createdBy;
    }

    public void setCreatedBy(User createdBy) {
        this.createdBy = createdBy;
    }

    public LocalDateTime getCreatedAt() {
        return createdAt;
    }
}
