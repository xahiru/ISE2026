package com.ebrms.rental;

import jakarta.persistence.LockModeType;
import java.util.List;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

public interface RentalRepository extends JpaRepository<Rental, Long> {

    List<Rental> findByCustomerIdOrderByStartTimeDesc(Long customerId);

    Optional<Rental> findByIdAndCustomerId(Long id, Long customerId);

    List<Rental> findAllByOrderByStartTimeDesc();

    List<Rental> findByStatusOrderByStartTimeDesc(Rental.Status status);

    List<Rental> findByCustomerIdAndStatusOrderByStartTimeDesc(Long customerId, Rental.Status status);

    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select r from Rental r where r.id = :id")
    Optional<Rental> findByIdForUpdate(@Param("id") Long id);

    long countByStatus(Rental.Status status);
}
