package com.ebrms.bicycle;

import com.ebrms.catalog.CatalogDtos.BicycleRequest;
import com.ebrms.catalog.CatalogDtos.BicycleResponse;
import com.ebrms.catalog.CatalogDtos.BicycleStatusRequest;
import jakarta.validation.Valid;
import java.util.List;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/admin/bicycles")
public class AdminBicycleController {

    private final BicycleService bicycleService;

    public AdminBicycleController(BicycleService bicycleService) {
        this.bicycleService = bicycleService;
    }

    @GetMapping
    public List<BicycleResponse> list(
            @RequestParam(required = false) Bicycle.Status status,
            @RequestParam(required = false) Long stationId) {
        return bicycleService.adminList(status, stationId);
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public BicycleResponse create(@Valid @RequestBody BicycleRequest request) {
        return bicycleService.create(request);
    }

    @PutMapping("/{id}")
    public BicycleResponse update(@PathVariable Long id, @Valid @RequestBody BicycleRequest request) {
        return bicycleService.update(id, request);
    }

    @PatchMapping("/{id}/status")
    public BicycleResponse changeStatus(@PathVariable Long id,
            @Valid @RequestBody BicycleStatusRequest request) {
        return bicycleService.changeStatus(id, request);
    }
}
