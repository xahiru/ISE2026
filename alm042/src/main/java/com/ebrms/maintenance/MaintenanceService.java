package com.ebrms.maintenance;

import com.ebrms.bicycle.Bicycle;
import com.ebrms.bicycle.BicycleRepository;
import com.ebrms.common.BadRequestException;
import com.ebrms.common.ConflictException;
import com.ebrms.common.ResourceNotFoundException;
import com.ebrms.maintenance.MaintenanceDtos.AdminTaskRequest;
import com.ebrms.maintenance.MaintenanceDtos.AdminTaskUpdateRequest;
import com.ebrms.maintenance.MaintenanceDtos.ReportRequest;
import com.ebrms.maintenance.MaintenanceDtos.StatusRequest;
import com.ebrms.maintenance.MaintenanceDtos.TaskResponse;
import com.ebrms.user.User;
import com.ebrms.user.UserRepository;
import java.time.LocalDateTime;
import java.util.List;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class MaintenanceService {

    private final MaintenanceTaskRepository maintenanceTaskRepository;
    private final BicycleRepository bicycleRepository;
    private final UserRepository userRepository;

    public MaintenanceService(
            MaintenanceTaskRepository maintenanceTaskRepository,
            BicycleRepository bicycleRepository,
            UserRepository userRepository) {
        this.maintenanceTaskRepository = maintenanceTaskRepository;
        this.bicycleRepository = bicycleRepository;
        this.userRepository = userRepository;
    }

    @Transactional
    public TaskResponse report(String username, ReportRequest request) {
        User reporter = findUser(username);
        Bicycle bicycle = findBicycle(request.bicycleId());

        if (bicycle.getStatus() == Bicycle.Status.AVAILABLE) {
            bicycle.setStatus(Bicycle.Status.MAINTENANCE);
            bicycleRepository.save(bicycle);
        }

        MaintenanceTask task = new MaintenanceTask();
        task.setBicycle(bicycle);
        task.setReportedBy(reporter);
        task.setAssignedStaff(reporter.getRole() == User.Role.MAINTENANCE_STAFF ? reporter : null);
        task.setDescription(request.description().trim());
        task.setPriority(request.priority());
        task.setStatus(MaintenanceTask.Status.OPEN);
        return TaskResponse.from(maintenanceTaskRepository.save(task));
    }

    @Transactional(readOnly = true)
    public List<TaskResponse> myTasks(String username) {
        User staff = findUser(username);
        return maintenanceTaskRepository.findByAssignedStaffIdAndStatusInOrderByCreatedAtDesc(
                        staff.getId(),
                        List.of(MaintenanceTask.Status.OPEN, MaintenanceTask.Status.IN_PROGRESS))
                .stream()
                .map(TaskResponse::from)
                .toList();
    }

    @Transactional(readOnly = true)
    public List<TaskResponse> myHistory(String username) {
        User staff = findUser(username);
        return maintenanceTaskRepository.findByAssignedStaffIdAndStatusOrderByResolvedAtDesc(
                        staff.getId(), MaintenanceTask.Status.RESOLVED)
                .stream()
                .map(TaskResponse::from)
                .toList();
    }

    @Transactional
    public TaskResponse updateStatus(String username, Long taskId, StatusRequest request) {
        User user = findUser(username);
        MaintenanceTask task = findTask(taskId);
        boolean admin = user.getRole() == User.Role.ADMIN;
        boolean assignedToUser = task.getAssignedStaff() != null
                && task.getAssignedStaff().getId().equals(user.getId());
        if (!admin && !assignedToUser) {
            throw new AccessDeniedException("This task is not assigned to you");
        }

        validateTransition(task.getStatus(), request.status());
        if (request.status() == MaintenanceTask.Status.RESOLVED
                && (request.resolutionNotes() == null || request.resolutionNotes().isBlank())) {
            throw new BadRequestException("Resolution notes are required when resolving a task");
        }

        task.setStatus(request.status());
        if (request.status() == MaintenanceTask.Status.RESOLVED) {
            task.setResolvedAt(LocalDateTime.now());
            task.setResolutionNotes(request.resolutionNotes().trim());
            // Flush the status change so the following query does not count this task
            // as still open.
            maintenanceTaskRepository.saveAndFlush(task);

            Bicycle bicycle = task.getBicycle();
            boolean otherOpenTasks = maintenanceTaskRepository.existsByBicycleIdAndStatusIn(
                    bicycle.getId(),
                    List.of(MaintenanceTask.Status.OPEN, MaintenanceTask.Status.IN_PROGRESS));
            if (!otherOpenTasks && bicycle.getStatus() == Bicycle.Status.MAINTENANCE) {
                bicycle.setStatus(Bicycle.Status.AVAILABLE);
                bicycleRepository.save(bicycle);
            }
            return TaskResponse.from(task);
        }
        return TaskResponse.from(maintenanceTaskRepository.save(task));
    }

    @Transactional(readOnly = true)
    public List<TaskResponse> adminList(MaintenanceTask.Status status, Long staffId) {
        return maintenanceTaskRepository.findAllByOrderByCreatedAtDesc().stream()
                .filter(task -> status == null || task.getStatus() == status)
                .filter(task -> staffId == null
                        || (task.getAssignedStaff() != null && task.getAssignedStaff().getId().equals(staffId)))
                .map(TaskResponse::from)
                .toList();
    }

    @Transactional
    public TaskResponse adminCreate(String adminUsername, AdminTaskRequest request) {
        User admin = findUser(adminUsername);
        Bicycle bicycle = findBicycle(request.bicycleId());
        User assignedStaff = request.assignedStaffId() == null ? null : findStaff(request.assignedStaffId());

        if (bicycle.getStatus() == Bicycle.Status.AVAILABLE) {
            bicycle.setStatus(Bicycle.Status.MAINTENANCE);
            bicycleRepository.save(bicycle);
        }

        MaintenanceTask task = new MaintenanceTask();
        task.setBicycle(bicycle);
        task.setReportedBy(admin);
        task.setAssignedStaff(assignedStaff);
        task.setDescription(request.description().trim());
        task.setPriority(request.priority());
        task.setStatus(MaintenanceTask.Status.OPEN);
        return TaskResponse.from(maintenanceTaskRepository.save(task));
    }

    @Transactional
    public TaskResponse adminUpdate(Long taskId, AdminTaskUpdateRequest request) {
        MaintenanceTask task = findTask(taskId);
        if (request.description() != null) {
            task.setDescription(request.description().trim());
        }
        if (request.priority() != null) {
            task.setPriority(request.priority());
        }
        if (request.assignedStaffId() != null) {
            task.setAssignedStaff(findStaff(request.assignedStaffId()));
        }
        return TaskResponse.from(maintenanceTaskRepository.save(task));
    }

    private void validateTransition(MaintenanceTask.Status current, MaintenanceTask.Status next) {
        if (current == MaintenanceTask.Status.RESOLVED) {
            throw new ConflictException("Task is already resolved");
        }
        if (next == MaintenanceTask.Status.OPEN) {
            throw new BadRequestException("A task cannot be moved back to OPEN");
        }
        if (current == MaintenanceTask.Status.OPEN && next != MaintenanceTask.Status.IN_PROGRESS) {
            throw new BadRequestException("An OPEN task must move to IN_PROGRESS first");
        }
        if (current == MaintenanceTask.Status.IN_PROGRESS && next != MaintenanceTask.Status.RESOLVED) {
            throw new BadRequestException("An IN_PROGRESS task must move to RESOLVED");
        }
    }

    private MaintenanceTask findTask(Long id) {
        return maintenanceTaskRepository.findById(id)
                .orElseThrow(() -> new ResourceNotFoundException("Maintenance task not found"));
    }

    private Bicycle findBicycle(Long id) {
        return bicycleRepository.findById(id)
                .orElseThrow(() -> new ResourceNotFoundException("Bicycle not found"));
    }

    private User findUser(String username) {
        return userRepository.findByUsername(username)
                .orElseThrow(() -> new ResourceNotFoundException("User not found"));
    }

    private User findStaff(Long id) {
        User user = userRepository.findById(id)
                .orElseThrow(() -> new ResourceNotFoundException("Maintenance staff not found"));
        if (user.getRole() != User.Role.MAINTENANCE_STAFF) {
            throw new BadRequestException("Assigned user is not maintenance staff");
        }
        return user;
    }
}
