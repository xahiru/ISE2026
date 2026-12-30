package com.ebrms.rental;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

import com.ebrms.bicycle.Bicycle;
import com.ebrms.bicycle.BicycleRepository;
import com.ebrms.common.ConflictException;
import com.ebrms.payment.Payment;
import com.ebrms.payment.PaymentRepository;
import com.ebrms.pricing.PricingConfig;
import com.ebrms.pricing.PricingConfigRepository;
import com.ebrms.rental.RentalDtos.RentalResponse;
import com.ebrms.rental.RentalDtos.ReturnRentalRequest;
import com.ebrms.rental.RentalDtos.ReturnResponse;
import com.ebrms.rental.RentalDtos.StartRentalRequest;
import com.ebrms.station.Station;
import com.ebrms.station.StationRepository;
import com.ebrms.user.User;
import com.ebrms.user.UserRepository;
import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.Optional;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.test.util.ReflectionTestUtils;

@ExtendWith(MockitoExtension.class)
class RentalServiceTest {

    @Mock
    private RentalRepository rentalRepository;

    @Mock
    private BicycleRepository bicycleRepository;

    @Mock
    private PricingConfigRepository pricingConfigRepository;

    @Mock
    private StationRepository stationRepository;

    @Mock
    private UserRepository userRepository;

    @Mock
    private PaymentRepository paymentRepository;

    private RentalService rentalService;

    @BeforeEach
    void setUp() {
        rentalService = new RentalService(
                rentalRepository,
                bicycleRepository,
                pricingConfigRepository,
                stationRepository,
                userRepository,
                paymentRepository,
                new RentalFeeCalculator());
    }

    @Test
    void startRentalMarksBicycleRentedAndCapturesPricingSnapshot() {
        User customer = user(1L, "customer");
        Station station = station(2L, "Main Station");
        Bicycle bicycle = bicycle(10L, "EB-001", station, Bicycle.Status.AVAILABLE);
        PricingConfig pricing = pricing(5L, "2.00", 1800, "2.00", true);

        when(pricingConfigRepository.findActiveForShare()).thenReturn(Optional.of(pricing));
        when(bicycleRepository.findByIdForUpdate(10L)).thenReturn(Optional.of(bicycle));
        when(userRepository.findByUsername("customer")).thenReturn(Optional.of(customer));
        when(bicycleRepository.save(any(Bicycle.class))).thenAnswer(invocation -> invocation.getArgument(0));
        when(rentalRepository.save(any(Rental.class))).thenAnswer(invocation -> invocation.getArgument(0));

        RentalResponse response = rentalService.startRental("customer", new StartRentalRequest(10L));

        assertEquals(Bicycle.Status.RENTED, bicycle.getStatus());
        assertEquals("ACTIVE", response.status());
        assertEquals(new BigDecimal("2.00"), response.pricingBasePrice());
        assertEquals(1800, response.pricingBaseDurationSeconds());
        assertEquals("CNY", response.pricingCurrency());
        verify(rentalRepository).save(any(Rental.class));
    }

    @Test
    void startRentalRejectsUnavailableBicycle() {
        Station station = station(2L, "Main Station");
        Bicycle bicycle = bicycle(10L, "EB-001", station, Bicycle.Status.RENTED);
        PricingConfig pricing = pricing(5L, "2.00", 1800, "2.00", true);

        when(pricingConfigRepository.findActiveForShare()).thenReturn(Optional.of(pricing));
        when(bicycleRepository.findByIdForUpdate(10L)).thenReturn(Optional.of(bicycle));

        assertThrows(ConflictException.class,
                () -> rentalService.startRental("customer", new StartRentalRequest(10L)));

        verify(rentalRepository, never()).save(any(Rental.class));
    }

    @Test
    void returnRentalCalculatesFeeFromSnapshotAndCreatesPayment() {
        User customer = user(1L, "customer");
        Station startStation = station(2L, "Start Station");
        Station returnStation = station(3L, "Return Station");
        Bicycle bicycle = bicycle(10L, "EB-001", startStation, Bicycle.Status.RENTED);
        PricingConfig pricing = pricing(5L, "2.00", 1800, "2.00", true);

        Rental rental = new Rental();
        ReflectionTestUtils.setField(rental, "id", 100L);
        rental.setCustomer(customer);
        rental.setBicycle(bicycle);
        rental.setStartStation(startStation);
        rental.setStartTime(LocalDateTime.now().minusMinutes(31));
        rental.setStatus(Rental.Status.ACTIVE);
        rental.setPricingConfig(pricing);
        rental.setPricingBasePrice(new BigDecimal("2.00"));
        rental.setPricingBaseDurationSeconds(1800);
        rental.setPricingMinimumCharge(new BigDecimal("2.00"));
        rental.setPricingMinimumChargeEnabled(true);
        rental.setPricingCurrency("CNY");
        rental.setPricingRoundingMode("HALF_UP");
        rental.setPricingEffectiveFrom(LocalDateTime.now().minusDays(1));

        when(rentalRepository.findByIdForUpdate(100L)).thenReturn(Optional.of(rental));
        when(stationRepository.findById(3L)).thenReturn(Optional.of(returnStation));
        when(bicycleRepository.findByIdForUpdate(10L)).thenReturn(Optional.of(bicycle));
        when(rentalRepository.save(any(Rental.class))).thenAnswer(invocation -> invocation.getArgument(0));
        when(bicycleRepository.save(any(Bicycle.class))).thenAnswer(invocation -> invocation.getArgument(0));
        when(paymentRepository.save(any(Payment.class))).thenAnswer(invocation -> invocation.getArgument(0));

        ReturnResponse response = rentalService.returnBicycle(
                "customer", 100L, new ReturnRentalRequest(3L));

        assertEquals(new BigDecimal("2.07"), response.totalFee());
        assertEquals(Rental.Status.COMPLETED, rental.getStatus());
        assertEquals(Bicycle.Status.AVAILABLE, bicycle.getStatus());
        assertEquals(returnStation, bicycle.getStation());
        assertEquals(new BigDecimal("2.07"), response.payment().amount());
        verifyNoInteractions(pricingConfigRepository);
    }

    private User user(Long id, String username) {
        User user = new User();
        ReflectionTestUtils.setField(user, "id", id);
        user.setUsername(username);
        user.setFullName(username);
        user.setEmail(username + "@example.com");
        user.setPhone("07701234567");
        user.setPasswordHash("hash");
        user.setRole(User.Role.CUSTOMER);
        user.setStatus(User.Status.ACTIVE);
        return user;
    }

    private Station station(Long id, String name) {
        Station station = new Station();
        ReflectionTestUtils.setField(station, "id", id);
        station.setName(name);
        station.setAddress("Address");
        station.setCapacity(10);
        station.setStatus(Station.Status.ACTIVE);
        return station;
    }

    private Bicycle bicycle(Long id, String code, Station station, Bicycle.Status status) {
        Bicycle bicycle = new Bicycle();
        ReflectionTestUtils.setField(bicycle, "id", id);
        bicycle.setCode(code);
        bicycle.setModel("Model");
        bicycle.setStation(station);
        bicycle.setStatus(status);
        return bicycle;
    }

    private PricingConfig pricing(Long id, String basePrice, int baseDurationSeconds,
            String minimumCharge, boolean minimumChargeEnabled) {
        PricingConfig pricing = new PricingConfig();
        ReflectionTestUtils.setField(pricing, "id", id);
        pricing.setBasePrice(new BigDecimal(basePrice));
        pricing.setBaseDurationSeconds(baseDurationSeconds);
        pricing.setMinimumCharge(new BigDecimal(minimumCharge));
        pricing.setMinimumChargeEnabled(minimumChargeEnabled);
        pricing.setCurrency("CNY");
        pricing.setRoundingMode("HALF_UP");
        pricing.setActive(true);
        pricing.setEffectiveFrom(LocalDateTime.now().minusDays(1));
        return pricing;
    }
}
