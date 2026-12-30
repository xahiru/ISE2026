package com.ebrms.pricing;

import com.ebrms.common.BadRequestException;
import com.ebrms.common.ConflictException;
import com.ebrms.common.ResourceNotFoundException;
import com.ebrms.pricing.PricingDtos.PricingHistoryResponse;
import com.ebrms.pricing.PricingDtos.PricingRequest;
import com.ebrms.pricing.PricingDtos.PricingResponse;
import com.ebrms.user.User;
import com.ebrms.user.UserRepository;
import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.List;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class PricingService {

    private final PricingConfigRepository pricingConfigRepository;
    private final UserRepository userRepository;

    public PricingService(PricingConfigRepository pricingConfigRepository, UserRepository userRepository) {
        this.pricingConfigRepository = pricingConfigRepository;
        this.userRepository = userRepository;
    }

    @Transactional(readOnly = true)
    public PricingResponse getCurrent() {
        PricingConfig config = pricingConfigRepository.findFirstByActiveTrueOrderByEffectiveFromDesc()
                .orElseThrow(() -> new ResourceNotFoundException("No active pricing configuration"));
        return PricingResponse.from(config);
    }

    @Transactional(readOnly = true)
    public PricingHistoryResponse history(int page, int size) {
        if (page < 0) {
            throw new BadRequestException("page must be zero or greater");
        }
        if (size < 1 || size > 100) {
            throw new BadRequestException("size must be between 1 and 100");
        }
        Page<PricingConfig> result = pricingConfigRepository.findAllByOrderByEffectiveFromDesc(PageRequest.of(page, size));
        List<PricingResponse> items = result.getContent().stream().map(PricingResponse::from).toList();
        return new PricingHistoryResponse(items, page, size, result.getTotalElements());
    }

    @Transactional
    public PricingResponse activate(PricingRequest request, String adminUsername) {
        validate(request);
        User admin = userRepository.findByUsername(adminUsername)
                .orElseThrow(() -> new ResourceNotFoundException("Administrator not found"));

        PricingConfig current = pricingConfigRepository.findActiveForUpdate()
                .orElseThrow(() -> new ConflictException(
                        "No active pricing configuration exists. Seed the initial configuration first."));

        LocalDateTime now = LocalDateTime.now();
        current.setActive(false);
        current.setEffectiveTo(now);
        // Flush the deactivation before inserting the new active row so the unique
        // active_marker constraint is satisfied.
        pricingConfigRepository.saveAndFlush(current);

        PricingConfig next = new PricingConfig();
        next.setBasePrice(request.basePrice());
        next.setBaseDurationSeconds(request.baseDurationSeconds());
        next.setMinimumCharge(request.minimumCharge());
        next.setMinimumChargeEnabled(request.minimumChargeEnabled());
        next.setCurrency(request.currency());
        next.setRoundingMode(request.roundingMode());
        next.setActive(true);
        next.setEffectiveFrom(now);
        next.setCreatedBy(admin);
        return PricingResponse.from(pricingConfigRepository.save(next));
    }

    private void validate(PricingRequest request) {
        if (request.basePrice() == null || request.basePrice().compareTo(BigDecimal.ZERO) <= 0) {
            throw new BadRequestException("basePrice must be greater than zero");
        }
        if (request.basePrice().scale() > 2) {
            throw new BadRequestException("basePrice must have at most two decimal places");
        }
        if (request.baseDurationSeconds() == null || request.baseDurationSeconds() <= 0) {
            throw new BadRequestException("baseDurationSeconds must be greater than zero");
        }
        if (request.minimumCharge() == null || request.minimumCharge().compareTo(BigDecimal.ZERO) < 0) {
            throw new BadRequestException("minimumCharge must be zero or greater");
        }
        if (request.minimumCharge().scale() > 2) {
            throw new BadRequestException("minimumCharge must have at most two decimal places");
        }
        if (!"CNY".equals(request.currency())) {
            throw new BadRequestException("Only the CNY currency code is supported");
        }
        if (!"HALF_UP".equals(request.roundingMode())) {
            throw new BadRequestException("Only HALF_UP rounding is supported");
        }
    }
}
