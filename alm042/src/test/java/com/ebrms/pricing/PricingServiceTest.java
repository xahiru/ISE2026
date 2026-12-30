package com.ebrms.pricing;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

import com.ebrms.common.BadRequestException;
import com.ebrms.pricing.PricingDtos.PricingRequest;
import com.ebrms.pricing.PricingDtos.PricingResponse;
import com.ebrms.user.User;
import com.ebrms.user.UserRepository;
import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.Optional;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.test.util.ReflectionTestUtils;

@ExtendWith(MockitoExtension.class)
class PricingServiceTest {

    @Mock
    private PricingConfigRepository pricingConfigRepository;

    @Mock
    private UserRepository userRepository;

    @InjectMocks
    private PricingService pricingService;

    @Test
    void activateDeactivatesOldConfigurationAndCreatesNewOne() {
        User admin = new User();
        ReflectionTestUtils.setField(admin, "id", 1L);
        admin.setUsername("admin");
        admin.setFullName("System Administrator");
        admin.setRole(User.Role.ADMIN);
        admin.setStatus(User.Status.ACTIVE);

        PricingConfig current = new PricingConfig();
        ReflectionTestUtils.setField(current, "id", 3L);
        current.setBasePrice(new BigDecimal("2.00"));
        current.setBaseDurationSeconds(1800);
        current.setMinimumCharge(new BigDecimal("2.00"));
        current.setMinimumChargeEnabled(true);
        current.setCurrency("CNY");
        current.setRoundingMode("HALF_UP");
        current.setActive(true);
        current.setEffectiveFrom(LocalDateTime.now().minusDays(1));
        current.setCreatedBy(admin);

        PricingRequest request = new PricingRequest(
                new BigDecimal("2.50"), 3600, new BigDecimal("3.00"), true, "CNY", "HALF_UP");

        when(userRepository.findByUsername("admin")).thenReturn(Optional.of(admin));
        when(pricingConfigRepository.findActiveForUpdate()).thenReturn(Optional.of(current));
        when(pricingConfigRepository.saveAndFlush(any(PricingConfig.class)))
                .thenAnswer(invocation -> invocation.getArgument(0));
        when(pricingConfigRepository.save(any(PricingConfig.class)))
                .thenAnswer(invocation -> invocation.getArgument(0));

        PricingResponse response = pricingService.activate(request, "admin");

        assertFalse(current.getActive());
        assertNotNull(current.getEffectiveTo());
        assertEquals(new BigDecimal("2.50"), response.basePrice());
        assertEquals("CNY", response.currency());
        assertEquals("RMB", response.currencyLabel());

        ArgumentCaptor<PricingConfig> captor = ArgumentCaptor.forClass(PricingConfig.class);
        verify(pricingConfigRepository).save(captor.capture());
        PricingConfig saved = captor.getValue();
        assertTrue(saved.getActive());
        assertEquals(new BigDecimal("2.50"), saved.getBasePrice());
        assertEquals(3600, saved.getBaseDurationSeconds());
        assertEquals(admin, saved.getCreatedBy());
    }

    @Test
    void activateRejectsInvalidCurrencyBeforeTouchingRepositories() {
        PricingRequest request = new PricingRequest(
                new BigDecimal("2.00"), 1800, new BigDecimal("2.00"), true, "USD", "HALF_UP");

        assertThrows(BadRequestException.class, () -> pricingService.activate(request, "admin"));

        verifyNoInteractions(userRepository, pricingConfigRepository);
        verify(pricingConfigRepository, never()).save(any(PricingConfig.class));
    }
}
