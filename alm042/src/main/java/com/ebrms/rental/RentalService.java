package com.ebrms.rental;

import com.ebrms.bicycle.Bicycle;
import com.ebrms.bicycle.BicycleRepository;
import com.ebrms.common.BadRequestException;
import com.ebrms.common.ConflictException;
import com.ebrms.common.ResourceNotFoundException;
import com.ebrms.payment.Payment;
import com.ebrms.payment.PaymentRepository;
import com.ebrms.pricing.PricingConfig;
import com.ebrms.pricing.PricingConfigRepository;
import com.ebrms.rental.RentalDtos.PaymentSummary;
import com.ebrms.rental.RentalDtos.RentalResponse;
import com.ebrms.rental.RentalDtos.ReturnRentalRequest;
import com.ebrms.rental.RentalDtos.ReturnResponse;
import com.ebrms.rental.RentalDtos.StartRentalRequest;
import com.ebrms.rental.RentalFeeCalculator.PricingSnapshot;
import com.ebrms.station.Station;
import com.ebrms.station.StationRepository;
import com.ebrms.user.User;
import com.ebrms.user.UserRepository;
import java.math.BigDecimal;
import java.time.Duration;
import java.time.LocalDateTime;
import java.util.List;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class RentalService {

    private final RentalRepository rentalRepository;
    private final BicycleRepository bicycleRepository;
    private final PricingConfigRepository pricingConfigRepository;
    private final StationRepository stationRepository;
    private final UserRepository userRepository;
    private final PaymentRepository paymentRepository;
    private final RentalFeeCalculator feeCalculator;

    public RentalService(
            RentalRepository rentalRepository,
            BicycleRepository bicycleRepository,
            PricingConfigRepository pricingConfigRepository,
            StationRepository stationRepository,
            UserRepository userRepository,
            PaymentRepository paymentRepository,
            RentalFeeCalculator feeCalculator) {
        this.rentalRepository = rentalRepository;
        this.bicycleRepository = bicycleRepository;
        this.pricingConfigRepository = pricingConfigRepository;
        this.stationRepository = stationRepository;
        this.userRepository = userRepository;
        this.paymentRepository = paymentRepository;
        this.feeCalculator = feeCalculator;
    }

    @Transactional
    public RentalResponse startRental(String username, StartRentalRequest request) {
        PricingConfig pricing = pricingConfigRepository.findActiveForShare()
                .orElseThrow(() -> new ConflictException(
                        "No active pricing configuration exists. Rental start is not possible."));

        Bicycle bicycle = bicycleRepository.findByIdForUpdate(request.bicycleId())
                .orElseThrow(() -> new ResourceNotFoundException("Bicycle not found"));
        if (bicycle.getStatus() != Bicycle.Status.AVAILABLE) {
            throw new ConflictException("Bicycle is not available for rent");
        }
        User customer = findUser(username);

        bicycle.setStatus(Bicycle.Status.RENTED);
        bicycleRepository.save(bicycle);

        LocalDateTime now = LocalDateTime.now();
        Rental rental = new Rental();
        rental.setCustomer(customer);
        rental.setBicycle(bicycle);
        rental.setStartStation(bicycle.getStation());
        rental.setStartTime(now);
        rental.setStatus(Rental.Status.ACTIVE);
        rental.setPricingConfig(pricing);
        rental.setPricingBasePrice(pricing.getBasePrice());
        rental.setPricingBaseDurationSeconds(pricing.getBaseDurationSeconds());
        rental.setPricingMinimumCharge(pricing.getMinimumCharge());
        rental.setPricingMinimumChargeEnabled(pricing.getMinimumChargeEnabled());
        rental.setPricingCurrency(pricing.getCurrency());
        rental.setPricingRoundingMode(pricing.getRoundingMode());
        rental.setPricingEffectiveFrom(pricing.getEffectiveFrom());

        return RentalResponse.from(rentalRepository.save(rental));
    }

    @Transactional
    public ReturnResponse returnBicycle(String username, Long rentalId, ReturnRentalRequest request) {
        Rental rental = rentalRepository.findByIdForUpdate(rentalId)
                .orElseThrow(() -> new ResourceNotFoundException("Rental not found"));
        if (!rental.getCustomer().getUsername().equals(username)) {
            throw new AccessDeniedException("This rental does not belong to you");
        }
        if (rental.getStatus() != Rental.Status.ACTIVE) {
            throw new ConflictException("Rental is not active");
        }

        Station returnStation = stationRepository.findById(request.returnStationId())
                .orElseThrow(() -> new ResourceNotFoundException("Return station not found"));
        if (returnStation.getStatus() != Station.Status.ACTIVE) {
            throw new BadRequestException("Return station is not active");
        }

        Bicycle bicycle = bicycleRepository.findByIdForUpdate(rental.getBicycle().getId())
                .orElseThrow(() -> new ResourceNotFoundException("Bicycle not found"));

        LocalDateTime endTime = LocalDateTime.now();
        long durationSeconds = Duration.between(rental.getStartTime(), endTime).getSeconds();
        if (durationSeconds < 0) {
            throw new BadRequestException("End time cannot be before start time");
        }

        PricingSnapshot snapshot = new PricingSnapshot(
                rental.getPricingBasePrice(),
                rental.getPricingBaseDurationSeconds(),
                rental.getPricingMinimumCharge(),
                rental.getPricingMinimumChargeEnabled());
        BigDecimal totalFee = feeCalculator.calculate(durationSeconds, snapshot);
        int durationMinutes = feeCalculator.durationMinutes(durationSeconds);

        rental.setEndStation(returnStation);
        rental.setEndTime(endTime);
        rental.setDurationMinutes(durationMinutes);
        rental.setStatus(Rental.Status.COMPLETED);
        rental.setTotalFee(totalFee);
        rentalRepository.save(rental);

        bicycle.setStation(returnStation);
        bicycle.setStatus(Bicycle.Status.AVAILABLE);
        bicycleRepository.save(bicycle);

        Payment payment = new Payment();
        payment.setRental(rental);
        payment.setCustomer(rental.getCustomer());
        payment.setAmount(totalFee);
        payment.setMethod(Payment.Method.SIMULATED);
        payment.setStatus(Payment.Status.PAID);
        payment.setPaidAt(endTime);
        paymentRepository.save(payment);

        return new ReturnResponse(
                rental.getId(),
                returnStation.getId(),
                endTime,
                durationMinutes,
                totalFee,
                "CNY",
                "RMB",
                PaymentSummary.from(payment));
    }

    @Transactional(readOnly = true)
    public List<RentalResponse> myRentals(String username) {
        User customer = findUser(username);
        return rentalRepository.findByCustomerIdOrderByStartTimeDesc(customer.getId()).stream()
                .map(RentalResponse::from)
                .toList();
    }

    @Transactional(readOnly = true)
    public RentalResponse getRental(Long rentalId, String username, boolean admin) {
        Rental rental = rentalRepository.findById(rentalId)
                .orElseThrow(() -> new ResourceNotFoundException("Rental not found"));
        if (!admin && !rental.getCustomer().getUsername().equals(username)) {
            throw new AccessDeniedException("This rental does not belong to you");
        }
        return RentalResponse.from(rental);
    }

    @Transactional(readOnly = true)
    public List<RentalResponse> adminList(Rental.Status status, Long customerId) {
        return rentalRepository.findAllByOrderByStartTimeDesc().stream()
                .filter(rental -> status == null || rental.getStatus() == status)
                .filter(rental -> customerId == null || rental.getCustomer().getId().equals(customerId))
                .map(RentalResponse::from)
                .toList();
    }

    private User findUser(String username) {
        return userRepository.findByUsername(username)
                .orElseThrow(() -> new ResourceNotFoundException("User not found"));
    }
}
