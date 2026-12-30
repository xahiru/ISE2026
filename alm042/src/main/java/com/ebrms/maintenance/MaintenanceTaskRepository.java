package com.ebrms.maintenance;

import java.util.Collection;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;

public interface MaintenanceTaskRepository extends JpaRepository<MaintenanceTask, Long> {

    List<MaintenanceTask> findByAssignedStaffIdAndStatusInOrderByCreatedAtDesc(
            Long staffId, Collection<MaintenanceTask.Status> statuses);

    List<MaintenanceTask> findByAssignedStaffIdAndStatusOrderByResolvedAtDesc(
            Long staffId, MaintenanceTask.Status status);

    List<MaintenanceTask> findAllByOrderByCreatedAtDesc();

    List<MaintenanceTask> findByStatusOrderByCreatedAtDesc(MaintenanceTask.Status status);

    List<MaintenanceTask> findByAssignedStaffIdOrderByCreatedAtDesc(Long staffId);

    boolean existsByBicycleIdAndStatusIn(Long bicycleId, Collection<MaintenanceTask.Status> statuses);

    long countByStatusIn(Collection<MaintenanceTask.Status> statuses);
}
