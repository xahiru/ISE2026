package com.ebrms.bicycle;

import com.ebrms.catalog.CatalogDtos.BicycleResponse;
import java.util.List;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/bicycles")
public class BicycleController {

    private final BicycleService bicycleService;

    public BicycleController(BicycleService bicycleService) {
        this.bicycleService = bicycleService;
    }

    @GetMapping("/available")
    public List<BicycleResponse> available(@RequestParam(required = false) Long stationId) {
        return bicycleService.listAvailable(stationId);
    }

    @GetMapping("/{id}")
    public BicycleResponse get(@PathVariable Long id) {
        return bicycleService.get(id);
    }
}
