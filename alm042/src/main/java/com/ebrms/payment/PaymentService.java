package com.ebrms.payment;

import com.ebrms.common.ResourceNotFoundException;
import com.ebrms.rental.RentalDtos.PaymentResponse;
import com.ebrms.user.User;
import com.ebrms.user.UserRepository;
import java.util.List;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class PaymentService {

    private final PaymentRepository paymentRepository;
    private final UserRepository userRepository;

    public PaymentService(PaymentRepository paymentRepository, UserRepository userRepository) {
        this.paymentRepository = paymentRepository;
        this.userRepository = userRepository;
    }

    @Transactional(readOnly = true)
    public List<PaymentResponse> myPayments(String username) {
        User customer = findUser(username);
        return paymentRepository.findByCustomerIdOrderByPaidAtDesc(customer.getId()).stream()
                .map(PaymentResponse::from)
                .toList();
    }

    @Transactional(readOnly = true)
    public PaymentResponse getPayment(Long paymentId, String username, boolean admin) {
        Payment payment = paymentRepository.findById(paymentId)
                .orElseThrow(() -> new ResourceNotFoundException("Payment not found"));
        if (!admin && !payment.getCustomer().getUsername().equals(username)) {
            throw new AccessDeniedException("This payment does not belong to you");
        }
        return PaymentResponse.from(payment);
    }

    @Transactional(readOnly = true)
    public List<PaymentResponse> adminList() {
        return paymentRepository.findAllByOrderByPaidAtDesc().stream()
                .map(PaymentResponse::from)
                .toList();
    }

    private User findUser(String username) {
        return userRepository.findByUsername(username)
                .orElseThrow(() -> new ResourceNotFoundException("User not found"));
    }
}
