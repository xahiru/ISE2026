package com.ebrms.maintenance;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.time.LocalDateTime;

public final class MaintenanceDtos {

    private MaintenanceDtos() {
    }

    public record ReportRequest(
            @NotNull Long bicycleId,
            @NotBlank @Size(min = 5, max = 1000) String description,
            @NotNull MaintenanceTask.Priority priority) {
    }

    public record StatusRequest(
            @NotNull MaintenanceTask.Status status,
            @Size(max = 1000) String resolutionNotes) {
    }

    public record AdminTaskRequest(
            @NotNull Long bicycleId,
            Long assignedStaffId,
            @NotBlank @Size(min = 5, max = 1000) String description,
            @NotNull MaintenanceTask.Priority priority) {
    }

    public record AdminTaskUpdateRequest(
            @Size(min = 5, max = 1000) String description,
            MaintenanceTask.Priority priority,
            Long assignedStaffId) {
    }

    public record TaskResponse(
            Long id,
            Long bicycleId,
            String bicycleCode,
            Long assignedStaffId,
            String assignedStaffName,
            Long reportedById,
            String reportedByName,
            String description,
            String priority,
            String status,
            String resolutionNotes,
            LocalDateTime createdAt,
            LocalDateTime updatedAt,
            LocalDateTime resolvedAt) {

        public static TaskResponse from(MaintenanceTask task) {
            return new TaskResponse(
                    task.getId(),
                    task.getBicycle().getId(),
                    task.getBicycle().getCode(),
                    task.getAssignedStaff() == null ? null : task.getAssignedStaff().getId(),
                    task.getAssignedStaff() == null ? null : task.getAssignedStaff().getFullName(),
                    task.getReportedBy().getId(),
                    task.getReportedBy().getFullName(),
                    task.getDescription(),
                    task.getPriority().name(),
                    task.getStatus().name(),
                    task.getResolutionNotes(),
                    task.getCreatedAt(),
                    task.getUpdatedAt(),
                    task.getResolvedAt());
        }
    }
}
