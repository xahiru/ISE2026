package com.ebrms.payment;

import java.math.BigDecimal;
import java.util.List;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;

public interface PaymentRepository extends JpaRepository<Payment, Long> {

    List<Payment> findByCustomerIdOrderByPaidAtDesc(Long customerId);

    Optional<Payment> findByIdAndCustomerId(Long id, Long customerId);

    List<Payment> findAllByOrderByPaidAtDesc();

    Optional<Payment> findByRentalId(Long rentalId);

    long countByStatus(Payment.Status status);

    @Query("select coalesce(sum(p.amount), 0) from Payment p")
    BigDecimal sumAmount();
}
