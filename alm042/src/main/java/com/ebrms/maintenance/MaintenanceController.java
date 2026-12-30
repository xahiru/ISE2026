package com.ebrms.maintenance;

import com.ebrms.bicycle.BicycleService;
import com.ebrms.catalog.CatalogDtos.BicycleResponse;
import com.ebrms.maintenance.MaintenanceDtos.ReportRequest;
import com.ebrms.maintenance.MaintenanceDtos.StatusRequest;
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
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/maintenance")
public class MaintenanceController {

    private final MaintenanceService maintenanceService;
    private final BicycleService bicycleService;

    public MaintenanceController(MaintenanceService maintenanceService, BicycleService bicycleService) {
        this.maintenanceService = maintenanceService;
        this.bicycleService = bicycleService;
    }

    @GetMapping("/bicycles")
    public List<BicycleResponse> bicycles() {
        return bicycleService.adminList(null, null);
    }

    @PostMapping("/reports")
    @ResponseStatus(HttpStatus.CREATED)
    public TaskResponse report(Authentication authentication,
            @Valid @RequestBody ReportRequest request) {
        return maintenanceService.report(authentication.getName(), request);
    }

    @GetMapping("/tasks/me")
    public List<TaskResponse> myTasks(Authentication authentication) {
        return maintenanceService.myTasks(authentication.getName());
    }

    @PutMapping("/tasks/{id}/status")
    public TaskResponse updateStatus(Authentication authentication,
            @PathVariable Long id,
            @Valid @RequestBody StatusRequest request) {
        return maintenanceService.updateStatus(authentication.getName(), id, request);
    }

    @GetMapping("/tasks/me/history")
    public List<TaskResponse> myHistory(Authentication authentication) {
        return maintenanceService.myHistory(authentication.getName());
    }
}
