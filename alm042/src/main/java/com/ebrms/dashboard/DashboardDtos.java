package com.ebrms.dashboard;

import java.math.BigDecimal;

public final class DashboardDtos {

    private DashboardDtos() {
    }

    public record SummaryResponse(
            long totalUsers,
            long customers,
            long maintenanceStaff,
            long availableBicycles,
            long rentedBicycles,
            long maintenanceBicycles,
            long unavailableBicycles,
            long activeRentals,
            long totalPayments,
            BigDecimal totalPaymentAmount,
            long openMaintenanceTasks) {
    }
}
