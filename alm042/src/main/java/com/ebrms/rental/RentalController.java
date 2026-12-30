package com.ebrms.rental;

import com.ebrms.rental.RentalDtos.RentalResponse;
import com.ebrms.rental.RentalDtos.ReturnRentalRequest;
import com.ebrms.rental.RentalDtos.ReturnResponse;
import com.ebrms.rental.RentalDtos.StartRentalRequest;
import jakarta.validation.Valid;
import java.util.List;
import org.springframework.http.HttpStatus;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/rentals")
public class RentalController {

    private final RentalService rentalService;

    public RentalController(RentalService rentalService) {
        this.rentalService = rentalService;
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public RentalResponse start(Authentication authentication,
            @Valid @RequestBody StartRentalRequest request) {
        return rentalService.startRental(authentication.getName(), request);
    }

    @PostMapping("/{id}/return")
    public ReturnResponse returnBicycle(Authentication authentication,
            @PathVariable Long id,
            @Valid @RequestBody ReturnRentalRequest request) {
        return rentalService.returnBicycle(authentication.getName(), id, request);
    }

    @GetMapping("/me")
    public List<RentalResponse> myRentals(Authentication authentication) {
        return rentalService.myRentals(authentication.getName());
    }

    @GetMapping("/{id}")
    public RentalResponse get(Authentication authentication, @PathVariable Long id) {
        return rentalService.getRental(id, authentication.getName(), isAdmin(authentication));
    }

    private boolean isAdmin(Authentication authentication) {
        return authentication.getAuthorities().stream()
                .anyMatch(authority -> authority.getAuthority().equals("ROLE_ADMIN"));
    }
}
