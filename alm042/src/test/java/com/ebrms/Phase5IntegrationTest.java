package com.ebrms;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.ebrms.bicycle.Bicycle;
import com.ebrms.bicycle.BicycleRepository;
import com.ebrms.common.ConflictException;
import com.ebrms.maintenance.MaintenanceDtos.ReportRequest;
import com.ebrms.maintenance.MaintenanceDtos.StatusRequest;
import com.ebrms.maintenance.MaintenanceDtos.TaskResponse;
import com.ebrms.maintenance.MaintenanceService;
import com.ebrms.maintenance.MaintenanceTask;
import com.ebrms.payment.PaymentRepository;
import com.ebrms.pricing.PricingConfig;
import com.ebrms.pricing.PricingConfigRepository;
import com.ebrms.pricing.PricingDtos.PricingRequest;
import com.ebrms.pricing.PricingDtos.PricingResponse;
import com.ebrms.pricing.PricingService;
import com.ebrms.rental.RentalDtos.RentalResponse;
import com.ebrms.rental.RentalDtos.ReturnRentalRequest;
import com.ebrms.rental.RentalDtos.ReturnResponse;
import com.ebrms.rental.RentalDtos.StartRentalRequest;
import com.ebrms.rental.RentalService;
import com.ebrms.station.Station;
import com.ebrms.station.StationRepository;
import com.ebrms.user.User;
import com.ebrms.user.UserRepository;
import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.Callable;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.web.client.TestRestTemplate;
import org.springframework.http.HttpEntity;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpMethod;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.crypto.password.PasswordEncoder;

@SpringBootTest(
        webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT,
        properties = {
                "app.jwt.secret=phase5-test-secret-key-at-least-32-bytes-long",
                "app.jwt.expiration-minutes=60",
                "app.admin.username=",
                "app.admin.password=",
                "app.admin.email=",
                "spring.sql.init.schema-locations=classpath:schema-phase5.sql",
                "spring.jpa.hibernate.naming.physical-strategy=com.ebrms.Phase5NamingStrategy"
        })
@EnabledIfEnvironmentVariable(named = "DB_PASSWORD", matches = ".+")
class Phase5IntegrationTest {

    @Autowired
    private TestRestTemplate rest;

    @Autowired
    private JdbcTemplate jdbc;

    @Autowired
    private UserRepository userRepository;

    @Autowired
    private StationRepository stationRepository;

    @Autowired
    private BicycleRepository bicycleRepository;

    @Autowired
    private PricingConfigRepository pricingConfigRepository;

    @Autowired
    private PaymentRepository paymentRepository;

    @Autowired
    private PasswordEncoder passwordEncoder;

    @Autowired
    private RentalService rentalService;

    @Autowired
    private PricingService pricingService;

    @Autowired
    private MaintenanceService maintenanceService;

    private String testPassword;
    private User admin;
    private User customer1;
    private User customer2;
    private User staff;
    private Station station1;
    private Station station2;
    private Bicycle bike1;
    private Bicycle bike2;

    @BeforeEach
    void setUp() {
        cleanup();
        testPassword = UUID.randomUUID().toString();
        admin = createUser("phase5_admin", User.Role.ADMIN);
        customer1 = createUser("phase5_customer1", User.Role.CUSTOMER);
        customer2 = createUser("phase5_customer2", User.Role.CUSTOMER);
        staff = createUser("phase5_staff", User.Role.MAINTENANCE_STAFF);
        station1 = createStation("phase5_station1");
        station2 = createStation("phase5_station2");
        bike1 = createBicycle("phase5_bike1", station1);
        bike2 = createBicycle("phase5_bike2", station2);
        createPricing();
    }

    @AfterEach
    void tearDown() {
        cleanup();
    }

    @Test
    void staticFrontendAssetsArePublic() {
        List<String> assets = List.of(
                "/", "/index.html", "/customer.html", "/admin.html", "/staff.html",
                "/css/styles.css", "/js/common.js", "/js/auth.js", "/js/customer.js",
                "/js/admin.js", "/js/staff.js");
        for (String asset : assets) {
            ResponseEntity<String> response = rest.getForEntity(asset, String.class);
            assertEquals(HttpStatus.OK, response.getStatusCode(), asset);
            assertFalse(response.getBody() == null || response.getBody().isBlank(), asset);
        }
    }

    @Test
    void authenticationJwtAndRoleAuthorization() {
        String customerToken = login(customer1.getUsername());
        ResponseEntity<String> me = rest.exchange("/api/auth/me", HttpMethod.GET,
                new HttpEntity<>(bearer(customerToken)), String.class);
        assertEquals(HttpStatus.OK, me.getStatusCode());

        ResponseEntity<String> forbidden = rest.exchange("/api/admin/users", HttpMethod.GET,
                new HttpEntity<>(bearer(customerToken)), String.class);
        assertEquals(HttpStatus.FORBIDDEN, forbidden.getStatusCode());

        ResponseEntity<String> anonymous = rest.getForEntity("/api/admin/users", String.class);
        assertEquals(HttpStatus.UNAUTHORIZED, anonymous.getStatusCode());

        HttpHeaders invalidHeaders = new HttpHeaders();
        invalidHeaders.setBearerAuth("invalid-token");
        ResponseEntity<String> invalidToken = rest.exchange("/api/auth/me", HttpMethod.GET,
                new HttpEntity<>(invalidHeaders), String.class);
        assertEquals(HttpStatus.UNAUTHORIZED, invalidToken.getStatusCode());

        String adminToken = login(admin.getUsername());
        ResponseEntity<String> adminUsers = rest.exchange("/api/admin/users", HttpMethod.GET,
                new HttpEntity<>(bearer(adminToken)), String.class);
        assertEquals(HttpStatus.OK, adminUsers.getStatusCode());
    }

    @Test
    void rentalReturnUsesCapturedPricingSnapshotAndActivationCreatesHistory() {
        RentalResponse oldRental = rentalService.startRental(customer1.getUsername(),
                new StartRentalRequest(bike1.getId()));
        assertEquals("ACTIVE", oldRental.status());
        assertEquals(0, new BigDecimal("2.00").compareTo(oldRental.pricingBasePrice()));

        PricingResponse newPricing = pricingService.activate(new PricingRequest(
                new BigDecimal("3.00"), 3600, new BigDecimal("4.00"), true, "CNY", "HALF_UP"),
                admin.getUsername());
        assertEquals(0, new BigDecimal("3.00").compareTo(newPricing.basePrice()));
        assertEquals("RMB", newPricing.currencyLabel());
        assertTrue(pricingService.history(0, 10).totalItems() >= 2);

        ReturnResponse oldReturn = rentalService.returnBicycle(customer1.getUsername(), oldRental.id(),
                new ReturnRentalRequest(station2.getId()));
        assertEquals(0, new BigDecimal("2.00").compareTo(oldReturn.totalFee()));
        assertEquals("PAID", oldReturn.payment().status());
        assertEquals(0, new BigDecimal("2.00").compareTo(oldReturn.payment().amount()));

        RentalResponse oldRentalAfter = rentalService.getRental(oldRental.id(), customer1.getUsername(), false);
        assertEquals(0, new BigDecimal("2.00").compareTo(oldRentalAfter.pricingBasePrice()));
        assertEquals(1800, oldRentalAfter.pricingBaseDurationSeconds().intValue());

        RentalResponse newRental = rentalService.startRental(customer2.getUsername(),
                new StartRentalRequest(bike2.getId()));
        assertEquals(0, new BigDecimal("3.00").compareTo(newRental.pricingBasePrice()));
        assertEquals(3600, newRental.pricingBaseDurationSeconds().intValue());
        assertEquals(0, new BigDecimal("4.00").compareTo(newRental.pricingMinimumCharge()));

        ReturnResponse newReturn = rentalService.returnBicycle(customer2.getUsername(), newRental.id(),
                new ReturnRentalRequest(station2.getId()));
        assertEquals(0, new BigDecimal("4.00").compareTo(newReturn.totalFee()));
    }

    @Test
    void concurrentRentalRequestsAllowOnlyOneWinner() throws Exception {
        ExecutorService pool = Executors.newFixedThreadPool(2);
        CountDownLatch ready = new CountDownLatch(2);
        CountDownLatch start = new CountDownLatch(1);
        try {
            Callable<Boolean> first = () -> attemptStart(customer1.getUsername(), bike1.getId(), ready, start);
            Callable<Boolean> second = () -> attemptStart(customer2.getUsername(), bike1.getId(), ready, start);
            Future<Boolean> firstResult = pool.submit(first);
            Future<Boolean> secondResult = pool.submit(second);

            assertTrue(ready.await(5, TimeUnit.SECONDS), "Concurrent tasks did not become ready");
            start.countDown();
            boolean firstWon = firstResult.get(20, TimeUnit.SECONDS);
            boolean secondWon = secondResult.get(20, TimeUnit.SECONDS);

            assertEquals(1, (firstWon ? 1 : 0) + (secondWon ? 1 : 0));
            assertEquals(Bicycle.Status.RENTED,
                    bicycleRepository.findById(bike1.getId()).orElseThrow().getStatus());
            Integer activeRentals = jdbc.queryForObject(
                    "SELECT COUNT(*) FROM phase5_rentals WHERE bicycle_id = ? AND status = 'ACTIVE'",
                    Integer.class, bike1.getId());
            assertEquals(1, activeRentals);
        } finally {
            pool.shutdownNow();
        }
    }

    private boolean attemptStart(String username, Long bicycleId, CountDownLatch ready, CountDownLatch start)
            throws Exception {
        ready.countDown();
        start.await(5, TimeUnit.SECONDS);
        try {
            rentalService.startRental(username, new StartRentalRequest(bicycleId));
            return true;
        } catch (ConflictException ex) {
            return false;
        }
    }

    @Test
    void concurrentPricingActivationKeepsOneActiveConfiguration() throws Exception {
        int before = jdbc.queryForObject("SELECT COUNT(*) FROM phase5_pricing_configs", Integer.class);
        ExecutorService pool = Executors.newFixedThreadPool(2);
        CountDownLatch ready = new CountDownLatch(2);
        CountDownLatch start = new CountDownLatch(1);
        try {
            Callable<Void> first = () -> activatePricing(
                    new BigDecimal("2.50"), 1800, new BigDecimal("2.50"), ready, start);
            Callable<Void> second = () -> activatePricing(
                    new BigDecimal("3.00"), 3600, new BigDecimal("4.00"), ready, start);
            Future<Void> firstResult = pool.submit(first);
            Future<Void> secondResult = pool.submit(second);

            assertTrue(ready.await(5, TimeUnit.SECONDS), "Concurrent tasks did not become ready");
            start.countDown();
            firstResult.get(20, TimeUnit.SECONDS);
            secondResult.get(20, TimeUnit.SECONDS);

            Integer active = jdbc.queryForObject(
                    "SELECT COUNT(*) FROM phase5_pricing_configs WHERE active = 1", Integer.class);
            assertEquals(1, active);
            Integer after = jdbc.queryForObject("SELECT COUNT(*) FROM phase5_pricing_configs", Integer.class);
            assertEquals(before + 2, after);

            BigDecimal current = pricingService.getCurrent().basePrice();
            assertTrue(current.compareTo(new BigDecimal("2.50")) == 0
                    || current.compareTo(new BigDecimal("3.00")) == 0);
        } finally {
            pool.shutdownNow();
        }
    }

    private Void activatePricing(BigDecimal basePrice, int baseDuration, BigDecimal minimum,
            CountDownLatch ready, CountDownLatch start) throws Exception {
        ready.countDown();
        start.await(5, TimeUnit.SECONDS);
        pricingService.activate(new PricingRequest(basePrice, baseDuration, minimum, true, "CNY", "HALF_UP"),
                admin.getUsername());
        return null;
    }

    @Test
    void maintenanceWorkflowRestoresBicycleAvailability() {
        TaskResponse reported = maintenanceService.report(staff.getUsername(),
                new ReportRequest(bike1.getId(), "Phase 5 brake problem", MaintenanceTask.Priority.HIGH));
        assertEquals("OPEN", reported.status());
        assertEquals(Bicycle.Status.MAINTENANCE,
                bicycleRepository.findById(bike1.getId()).orElseThrow().getStatus());

        TaskResponse inProgress = maintenanceService.updateStatus(staff.getUsername(), reported.id(),
                new StatusRequest(MaintenanceTask.Status.IN_PROGRESS, null));
        assertEquals("IN_PROGRESS", inProgress.status());

        TaskResponse resolved = maintenanceService.updateStatus(staff.getUsername(), reported.id(),
                new StatusRequest(MaintenanceTask.Status.RESOLVED, "Brake replaced"));
        assertEquals("RESOLVED", resolved.status());
        assertEquals(Bicycle.Status.AVAILABLE,
                bicycleRepository.findById(bike1.getId()).orElseThrow().getStatus());
    }

    @Test
    void unavailableBicycleDoesNotCreatePartialRental() {
        rentalService.startRental(customer1.getUsername(), new StartRentalRequest(bike1.getId()));

        assertThrows(ConflictException.class, () -> rentalService.startRental(customer2.getUsername(),
                new StartRentalRequest(bike1.getId())));

        Integer rentals = jdbc.queryForObject(
                "SELECT COUNT(*) FROM phase5_rentals WHERE bicycle_id = ?", Integer.class, bike1.getId());
        assertEquals(1, rentals);
        assertEquals(0, paymentRepository.count());
        assertEquals(Bicycle.Status.RENTED,
                bicycleRepository.findById(bike1.getId()).orElseThrow().getStatus());
    }

    @Test
    void validationAuthorizationAndErrorResponsesAreConsistent() {
        ResponseEntity<String> invalidRegistration = rest.postForEntity("/api/auth/register",
                Map.of("username", "x", "email", "bad", "fullName", "", "phone", "x", "password", "short"),
                String.class);
        assertEquals(HttpStatus.BAD_REQUEST, invalidRegistration.getStatusCode());
        assertTrue(invalidRegistration.getBody().contains("fieldErrors"));

        ResponseEntity<String> duplicateUsername = rest.postForEntity("/api/auth/register",
                Map.of("username", customer1.getUsername(), "email", "phase5_new@example.com",
                        "fullName", "Duplicate", "phone", "07701234567", "password", "StrongPass123"),
                String.class);
        assertEquals(HttpStatus.CONFLICT, duplicateUsername.getStatusCode());

        String adminToken = login(admin.getUsername());
        String customerToken = login(customer1.getUsername());

        ResponseEntity<String> invalidEnum = rest.exchange("/api/admin/rentals?status=INVALID",
                HttpMethod.GET, new HttpEntity<>(bearer(adminToken)), String.class);
        assertEquals(HttpStatus.BAD_REQUEST, invalidEnum.getStatusCode());

        ResponseEntity<String> forbiddenPricing = rest.exchange("/api/admin/pricing", HttpMethod.POST,
                new HttpEntity<>(Map.of(
                        "basePrice", 2.00,
                        "baseDurationSeconds", 1800,
                        "minimumCharge", 2.00,
                        "minimumChargeEnabled", true,
                        "currency", "CNY",
                        "roundingMode", "HALF_UP"), bearer(customerToken)), String.class);
        assertEquals(HttpStatus.FORBIDDEN, forbiddenPricing.getStatusCode());

        ResponseEntity<String> invalidCurrency = rest.exchange("/api/admin/pricing", HttpMethod.POST,
                new HttpEntity<>(Map.of(
                        "basePrice", 2.00,
                        "baseDurationSeconds", 1800,
                        "minimumCharge", 2.00,
                        "minimumChargeEnabled", true,
                        "currency", "USD",
                        "roundingMode", "HALF_UP"), bearer(adminToken)), String.class);
        assertEquals(HttpStatus.BAD_REQUEST, invalidCurrency.getStatusCode());

        ResponseEntity<String> duplicateStation = rest.exchange("/api/admin/stations", HttpMethod.POST,
                new HttpEntity<>(Map.of("name", station1.getName(), "address", "Duplicate", "capacity", 10),
                        bearer(adminToken)), String.class);
        assertEquals(HttpStatus.CONFLICT, duplicateStation.getStatusCode());

        ResponseEntity<String> duplicateBicycle = rest.exchange("/api/admin/bicycles", HttpMethod.POST,
                new HttpEntity<>(Map.of("code", bike1.getCode(), "model", "Duplicate", "stationId", station1.getId()),
                        bearer(adminToken)), String.class);
        assertEquals(HttpStatus.CONFLICT, duplicateBicycle.getStatusCode());

        HttpHeaders jsonHeaders = new HttpHeaders();
        jsonHeaders.setContentType(MediaType.APPLICATION_JSON);
        ResponseEntity<String> malformed = rest.exchange("/api/auth/login", HttpMethod.POST,
                new HttpEntity<>("{bad json", jsonHeaders), String.class);
        assertEquals(HttpStatus.BAD_REQUEST, malformed.getStatusCode());
    }

    private String login(String username) {
        ResponseEntity<Map> response = rest.postForEntity("/api/auth/login",
                Map.of("username", username, "password", testPassword), Map.class);
        assertEquals(HttpStatus.OK, response.getStatusCode());
        return (String) response.getBody().get("token");
    }

    private HttpHeaders bearer(String token) {
        HttpHeaders headers = new HttpHeaders();
        headers.setBearerAuth(token);
        return headers;
    }

    private User createUser(String username, User.Role role) {
        User user = new User();
        user.setUsername(username);
        user.setEmail(username + "@example.com");
        user.setPasswordHash(passwordEncoder.encode(testPassword));
        user.setFullName(username.replace('_', ' '));
        user.setPhone("07701234567");
        user.setRole(role);
        user.setStatus(User.Status.ACTIVE);
        return userRepository.save(user);
    }

    private Station createStation(String name) {
        Station station = new Station();
        station.setName(name);
        station.setAddress("Phase 5 test address");
        station.setCapacity(10);
        station.setStatus(Station.Status.ACTIVE);
        return stationRepository.save(station);
    }

    private Bicycle createBicycle(String code, Station station) {
        Bicycle bicycle = new Bicycle();
        bicycle.setCode(code);
        bicycle.setModel("Phase 5 test model");
        bicycle.setStation(station);
        bicycle.setStatus(Bicycle.Status.AVAILABLE);
        return bicycleRepository.save(bicycle);
    }

    private void createPricing() {
        PricingConfig pricing = new PricingConfig();
        pricing.setBasePrice(new BigDecimal("2.00"));
        pricing.setBaseDurationSeconds(1800);
        pricing.setMinimumCharge(new BigDecimal("2.00"));
        pricing.setMinimumChargeEnabled(true);
        pricing.setCurrency("CNY");
        pricing.setRoundingMode("HALF_UP");
        pricing.setActive(true);
        pricing.setEffectiveFrom(LocalDateTime.now());
        pricing.setCreatedBy(admin);
        pricingConfigRepository.save(pricing);
    }

    private void cleanup() {
        // These tables are dedicated to Phase 5 tests and are never the main
        // application tables. User-created data is not touched.
        jdbc.update("DELETE FROM phase5_payments");
        jdbc.update("DELETE FROM phase5_rentals");
        jdbc.update("DELETE FROM phase5_maintenance_tasks");
        jdbc.update("DELETE FROM phase5_bicycles");
        jdbc.update("DELETE FROM phase5_stations");
        jdbc.update("DELETE FROM phase5_pricing_configs");
        jdbc.update("DELETE FROM phase5_users");
    }
}
