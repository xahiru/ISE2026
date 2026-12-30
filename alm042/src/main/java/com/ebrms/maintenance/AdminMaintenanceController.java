package com.ebrms.maintenance;

import com.ebrms.maintenance.MaintenanceDtos.AdminTaskRequest;
import com.ebrms.maintenance.MaintenanceDtos.AdminTaskUpdateRequest;
import com.ebrms.maintenance.MaintenanceDtos.TaskResponse;
import jakarta.validation.Valid;
import java.util.List;
import org.springframework.http.HttpStatus;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/admin/maintenance/tasks")
public class AdminMaintenanceController {

    private final MaintenanceService maintenanceService;

    public AdminMaintenanceController(MaintenanceService maintenanceService) {
        this.maintenanceService = maintenanceService;
    }

    @GetMapping
    public List<TaskResponse> list(
            @RequestParam(required = false) MaintenanceTask.Status status,
            @RequestParam(required = false) Long staffId) {
        return maintenanceService.adminList(status, staffId);
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public TaskResponse create(Authentication authentication,
            @Valid @RequestBody AdminTaskRequest request) {
        return maintenanceService.adminCreate(authentication.getName(), request);
    }

    @PutMapping("/{id}")
    public TaskResponse update(@PathVariable Long id,
            @Valid @RequestBody AdminTaskUpdateRequest request) {
        return maintenanceService.adminUpdate(id, request);
    }
}
