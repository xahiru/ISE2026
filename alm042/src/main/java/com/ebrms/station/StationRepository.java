package com.ebrms.station;

import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;

public interface StationRepository extends JpaRepository<Station, Long> {

    List<Station> findAllByStatusOrderByNameAsc(Station.Status status);

    boolean existsByName(String name);

    long countByStatus(Station.Status status);
}
