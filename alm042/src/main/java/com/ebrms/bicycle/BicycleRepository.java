package com.ebrms.bicycle;

import jakarta.persistence.LockModeType;
import java.util.List;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

public interface BicycleRepository extends JpaRepository<Bicycle, Long> {

    boolean existsByCode(String code);

    List<Bicycle> findAllByStatusOrderByCodeAsc(Bicycle.Status status);

    List<Bicycle> findAllByStationIdAndStatusOrderByCodeAsc(Long stationId, Bicycle.Status status);

    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select b from Bicycle b where b.id = :id")
    Optional<Bicycle> findByIdForUpdate(@Param("id") Long id);

    long countByStatus(Bicycle.Status status);
}
