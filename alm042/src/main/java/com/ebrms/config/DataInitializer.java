package com.ebrms.config;

import com.ebrms.pricing.PricingConfig;
import com.ebrms.pricing.PricingConfigRepository;
import com.ebrms.user.User;
import com.ebrms.user.UserRepository;
import java.math.BigDecimal;
import java.time.LocalDateTime;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.CommandLineRunner;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

@Component
@Transactional
public class DataInitializer implements CommandLineRunner {

    private static final Logger log = LoggerFactory.getLogger(DataInitializer.class);

    private final UserRepository userRepository;
    private final PricingConfigRepository pricingConfigRepository;
    private final PasswordEncoder passwordEncoder;
    private final String adminUsername;
    private final String adminPassword;
    private final String adminEmail;
    private final String adminFullName;
    private final String adminPhone;
    private final BigDecimal defaultBasePrice;
    private final int defaultBaseDurationSeconds;
    private final BigDecimal defaultMinimumCharge;
    private final boolean defaultMinimumChargeEnabled;

    public DataInitializer(
            UserRepository userRepository,
            PricingConfigRepository pricingConfigRepository,
            PasswordEncoder passwordEncoder,
            @Value("${app.admin.username:}") String adminUsername,
            @Value("${app.admin.password:}") String adminPassword,
            @Value("${app.admin.email:}") String adminEmail,
            @Value("${app.admin.full-name:System Administrator}") String adminFullName,
            @Value("${app.admin.phone:00000000000}") String adminPhone,
            @Value("${app.pricing.default-base-price:2.00}") BigDecimal defaultBasePrice,
            @Value("${app.pricing.default-base-duration-seconds:1800}") int defaultBaseDurationSeconds,
            @Value("${app.pricing.default-minimum-charge:2.00}") BigDecimal defaultMinimumCharge,
            @Value("${app.pricing.default-minimum-charge-enabled:true}") boolean defaultMinimumChargeEnabled) {
        this.userRepository = userRepository;
        this.pricingConfigRepository = pricingConfigRepository;
        this.passwordEncoder = passwordEncoder;
        this.adminUsername = adminUsername;
        this.adminPassword = adminPassword;
        this.adminEmail = adminEmail;
        this.adminFullName = adminFullName;
        this.adminPhone = adminPhone;
        this.defaultBasePrice = defaultBasePrice;
        this.defaultBaseDurationSeconds = defaultBaseDurationSeconds;
        this.defaultMinimumCharge = defaultMinimumCharge;
        this.defaultMinimumChargeEnabled = defaultMinimumChargeEnabled;
    }

    @Override
    public void run(String... args) {
        User admin = ensureAdmin();
        ensureDefaultPricing(admin);
    }

    private User ensureAdmin() {
        if (adminUsername.isBlank() || adminPassword.isBlank() || adminEmail.isBlank()) {
            log.warn("Admin bootstrap skipped: set ADMIN_USERNAME, ADMIN_PASSWORD, and ADMIN_EMAIL to create the initial administrator.");
            return null;
        }

        User existing = userRepository.findByUsername(adminUsername).orElse(null);
        if (existing != null) {
            if (existing.getRole() != User.Role.ADMIN) {
                log.warn("Configured admin username '{}' exists but is not an ADMIN account.", adminUsername);
                return userRepository.findAllByRole(User.Role.ADMIN).stream().findFirst().orElse(null);
            }
            return existing;
        }

        if (userRepository.existsByEmail(adminEmail)) {
            log.warn("Admin bootstrap skipped: email '{}' is already used by another account.", adminEmail);
            return userRepository.findAllByRole(User.Role.ADMIN).stream().findFirst().orElse(null);
        }

        User admin = new User();
        admin.setUsername(adminUsername);
        admin.setEmail(adminEmail);
        admin.setPasswordHash(passwordEncoder.encode(adminPassword));
        admin.setFullName(adminFullName);
        admin.setPhone(adminPhone);
        admin.setRole(User.Role.ADMIN);
        admin.setStatus(User.Status.ACTIVE);
        User saved = userRepository.save(admin);
        log.info("Initial administrator account '{}' created.", adminUsername);
        return saved;
    }

    private void ensureDefaultPricing(User admin) {
        if (pricingConfigRepository.findFirstByActiveTrueOrderByEffectiveFromDesc().isPresent()) {
            return;
        }
        if (admin == null) {
            log.warn("Default pricing not seeded because no administrator account is available.");
            return;
        }

        PricingConfig pricing = new PricingConfig();
        pricing.setBasePrice(defaultBasePrice);
        pricing.setBaseDurationSeconds(defaultBaseDurationSeconds);
        pricing.setMinimumCharge(defaultMinimumCharge);
        pricing.setMinimumChargeEnabled(defaultMinimumChargeEnabled);
        pricing.setCurrency("CNY");
        pricing.setRoundingMode("HALF_UP");
        pricing.setActive(true);
        pricing.setEffectiveFrom(LocalDateTime.now());
        pricing.setCreatedBy(admin);
        pricingConfigRepository.save(pricing);
        log.info("Default pricing configuration seeded (2.00 per 1800 seconds, minimum 2.00, CNY).");
    }
}
