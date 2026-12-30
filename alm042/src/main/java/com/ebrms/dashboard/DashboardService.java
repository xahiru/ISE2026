package com.ebrms.dashboard;

import com.ebrms.bicycle.Bicycle;
import com.ebrms.bicycle.BicycleRepository;
import com.ebrms.dashboard.DashboardDtos.SummaryResponse;
import com.ebrms.maintenance.MaintenanceTask;
import com.ebrms.maintenance.MaintenanceTaskRepository;
import com.ebrms.payment.PaymentRepository;
import com.ebrms.rental.Rental;
import com.ebrms.rental.RentalRepository;
import com.ebrms.user.User;
import com.ebrms.user.UserRepository;
import java.math.BigDecimal;
import java.util.List;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class DashboardService {

    private final UserRepository userRepository;
    private final BicycleRepository bicycleRepository;
    private final RentalRepository rentalRepository;
    private final PaymentRepository paymentRepository;
    private final MaintenanceTaskRepository maintenanceTaskRepository;

    public DashboardService(
            UserRepository userRepository,
            BicycleRepository bicycleRepository,
            RentalRepository rentalRepository,
            PaymentRepository paymentRepository,
            MaintenanceTaskRepository maintenanceTaskRepository) {
        this.userRepository = userRepository;
        this.bicycleRepository = bicycleRepository;
        this.rentalRepository = rentalRepository;
        this.paymentRepository = paymentRepository;
        this.maintenanceTaskRepository = maintenanceTaskRepository;
    }

    @Transactional(readOnly = true)
    public SummaryResponse summary() {
        BigDecimal paymentAmount = paymentRepository.sumAmount();
        return new SummaryResponse(
                userRepository.count(),
                userRepository.countByRole(User.Role.CUSTOMER),
                userRepository.countByRole(User.Role.MAINTENANCE_STAFF),
                bicycleRepository.countByStatus(Bicycle.Status.AVAILABLE),
                bicycleRepository.countByStatus(Bicycle.Status.RENTED),
                bicycleRepository.countByStatus(Bicycle.Status.MAINTENANCE),
                bicycleRepository.countByStatus(Bicycle.Status.UNAVAILABLE),
                rentalRepository.countByStatus(Rental.Status.ACTIVE),
                paymentRepository.count(),
                paymentAmount == null ? BigDecimal.ZERO : paymentAmount,
                maintenanceTaskRepository.countByStatusIn(
                        List.of(MaintenanceTask.Status.OPEN, MaintenanceTask.Status.IN_PROGRESS)));
    }
}
