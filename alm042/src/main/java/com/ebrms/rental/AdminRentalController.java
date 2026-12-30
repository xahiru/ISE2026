package com.ebrms.rental;

import com.ebrms.payment.PaymentService;
import com.ebrms.rental.RentalDtos.PaymentResponse;
import com.ebrms.rental.RentalDtos.RentalResponse;
import java.util.List;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/admin")
public class AdminRentalController {

    private final RentalService rentalService;
    private final PaymentService paymentService;

    public AdminRentalController(RentalService rentalService, PaymentService paymentService) {
        this.rentalService = rentalService;
        this.paymentService = paymentService;
    }

    @GetMapping("/rentals")
    public List<RentalResponse> rentals(
            @RequestParam(required = false) Rental.Status status,
            @RequestParam(required = false) Long customerId) {
        return rentalService.adminList(status, customerId);
    }

    @GetMapping("/payments")
    public List<PaymentResponse> payments() {
        return paymentService.adminList();
    }
}
