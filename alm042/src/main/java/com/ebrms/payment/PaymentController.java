package com.ebrms.payment;

import com.ebrms.rental.RentalDtos.PaymentResponse;
import java.util.List;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/payments")
public class PaymentController {

    private final PaymentService paymentService;

    public PaymentController(PaymentService paymentService) {
        this.paymentService = paymentService;
    }

    @GetMapping("/me")
    public List<PaymentResponse> myPayments(Authentication authentication) {
        return paymentService.myPayments(authentication.getName());
    }

    @GetMapping("/{id}")
    public PaymentResponse get(Authentication authentication, @PathVariable Long id) {
        return paymentService.getPayment(id, authentication.getName(), isAdmin(authentication));
    }

    private boolean isAdmin(Authentication authentication) {
        return authentication.getAuthorities().stream()
                .anyMatch(authority -> authority.getAuthority().equals("ROLE_ADMIN"));
    }
}
