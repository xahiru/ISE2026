package com.ebrms.pricing;

import com.ebrms.pricing.PricingDtos.PricingHistoryResponse;
import com.ebrms.pricing.PricingDtos.PricingRequest;
import com.ebrms.pricing.PricingDtos.PricingResponse;
import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/admin/pricing")
public class AdminPricingController {

    private final PricingService pricingService;

    public AdminPricingController(PricingService pricingService) {
        this.pricingService = pricingService;
    }

    @GetMapping("/current")
    public PricingResponse current() {
        return pricingService.getCurrent();
    }

    @GetMapping("/history")
    public PricingHistoryResponse history(
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "20") int size) {
        return pricingService.history(page, size);
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public PricingResponse activate(Authentication authentication,
            @Valid @RequestBody PricingRequest request) {
        return pricingService.activate(request, authentication.getName());
    }
}
