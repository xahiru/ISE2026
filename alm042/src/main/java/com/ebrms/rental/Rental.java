package com.ebrms.rental;

import com.ebrms.bicycle.Bicycle;
import com.ebrms.common.BaseEntity;
import com.ebrms.pricing.PricingConfig;
import com.ebrms.station.Station;
import com.ebrms.user.User;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.FetchType;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.Table;
import java.math.BigDecimal;
import java.time.LocalDateTime;

@Entity
@Table(name = "rentals")
public class Rental extends BaseEntity {

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "customer_id", nullable = false)
    private User customer;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "bicycle_id", nullable = false)
    private Bicycle bicycle;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "start_station_id", nullable = false)
    private Station startStation;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "end_station_id")
    private Station endStation;

    @Column(name = "start_time", nullable = false)
    private LocalDateTime startTime;

    @Column(name = "end_time")
    private LocalDateTime endTime;

    @Column(name = "duration_minutes")
    private Integer durationMinutes;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 20)
    private Status status;

    @Column(name = "total_fee", precision = 10, scale = 2)
    private BigDecimal totalFee;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "pricing_config_id", nullable = false)
    private PricingConfig pricingConfig;

    @Column(name = "pricing_base_price", nullable = false, precision = 10, scale = 2, updatable = false)
    private BigDecimal pricingBasePrice;

    @Column(name = "pricing_base_duration_seconds", nullable = false, updatable = false)
    private Integer pricingBaseDurationSeconds;

    @Column(name = "pricing_minimum_charge", nullable = false, precision = 10, scale = 2, updatable = false)
    private BigDecimal pricingMinimumCharge;

    @Column(name = "pricing_minimum_charge_enabled", nullable = false, updatable = false)
    private Boolean pricingMinimumChargeEnabled;

    @Column(name = "pricing_currency", nullable = false, length = 3, updatable = false)
    private String pricingCurrency;

    @Column(name = "pricing_rounding_mode", nullable = false, length = 20, updatable = false)
    private String pricingRoundingMode;

    @Column(name = "pricing_effective_from", nullable = false, updatable = false)
    private LocalDateTime pricingEffectiveFrom;

    public User getCustomer() {
        return customer;
    }

    public void setCustomer(User customer) {
        this.customer = customer;
    }

    public Bicycle getBicycle() {
        return bicycle;
    }

    public void setBicycle(Bicycle bicycle) {
        this.bicycle = bicycle;
    }

    public Station getStartStation() {
        return startStation;
    }

    public void setStartStation(Station startStation) {
        this.startStation = startStation;
    }

    public Station getEndStation() {
        return endStation;
    }

    public void setEndStation(Station endStation) {
        this.endStation = endStation;
    }

    public LocalDateTime getStartTime() {
        return startTime;
    }

    public void setStartTime(LocalDateTime startTime) {
        this.startTime = startTime;
    }

    public LocalDateTime getEndTime() {
        return endTime;
    }

    public void setEndTime(LocalDateTime endTime) {
        this.endTime = endTime;
    }

    public Integer getDurationMinutes() {
        return durationMinutes;
    }

    public void setDurationMinutes(Integer durationMinutes) {
        this.durationMinutes = durationMinutes;
    }

    public Status getStatus() {
        return status;
    }

    public void setStatus(Status status) {
        this.status = status;
    }

    public BigDecimal getTotalFee() {
        return totalFee;
    }

    public void setTotalFee(BigDecimal totalFee) {
        this.totalFee = totalFee;
    }

    public PricingConfig getPricingConfig() {
        return pricingConfig;
    }

    public void setPricingConfig(PricingConfig pricingConfig) {
        this.pricingConfig = pricingConfig;
    }

    public BigDecimal getPricingBasePrice() {
        return pricingBasePrice;
    }

    public void setPricingBasePrice(BigDecimal pricingBasePrice) {
        this.pricingBasePrice = pricingBasePrice;
    }

    public Integer getPricingBaseDurationSeconds() {
        return pricingBaseDurationSeconds;
    }

    public void setPricingBaseDurationSeconds(Integer pricingBaseDurationSeconds) {
        this.pricingBaseDurationSeconds = pricingBaseDurationSeconds;
    }

    public BigDecimal getPricingMinimumCharge() {
        return pricingMinimumCharge;
    }

    public void setPricingMinimumCharge(BigDecimal pricingMinimumCharge) {
        this.pricingMinimumCharge = pricingMinimumCharge;
    }

    public Boolean getPricingMinimumChargeEnabled() {
        return pricingMinimumChargeEnabled;
    }

    public void setPricingMinimumChargeEnabled(Boolean pricingMinimumChargeEnabled) {
        this.pricingMinimumChargeEnabled = pricingMinimumChargeEnabled;
    }

    public String getPricingCurrency() {
        return pricingCurrency;
    }

    public void setPricingCurrency(String pricingCurrency) {
        this.pricingCurrency = pricingCurrency;
    }

    public String getPricingRoundingMode() {
        return pricingRoundingMode;
    }

    public void setPricingRoundingMode(String pricingRoundingMode) {
        this.pricingRoundingMode = pricingRoundingMode;
    }

    public LocalDateTime getPricingEffectiveFrom() {
        return pricingEffectiveFrom;
    }

    public void setPricingEffectiveFrom(LocalDateTime pricingEffectiveFrom) {
        this.pricingEffectiveFrom = pricingEffectiveFrom;
    }

    public enum Status {
        ACTIVE,
        COMPLETED
    }
}
