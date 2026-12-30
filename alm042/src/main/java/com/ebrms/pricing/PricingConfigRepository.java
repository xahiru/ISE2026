package com.ebrms.pricing;

import jakarta.persistence.LockModeType;
import java.util.Optional;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;

public interface PricingConfigRepository extends JpaRepository<PricingConfig, Long> {

    Optional<PricingConfig> findFirstByActiveTrueOrderByEffectiveFromDesc();

    Page<PricingConfig> findAllByOrderByEffectiveFromDesc(Pageable pageable);

    @Lock(LockModeType.PESSIMISTIC_READ)
    @Query("select p from PricingConfig p where p.activeMarker = 1")
    Optional<PricingConfig> findActiveForShare();

    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select p from PricingConfig p where p.activeMarker = 1")
    Optional<PricingConfig> findActiveForUpdate();
}
