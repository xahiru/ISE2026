package com.ebrms.station;

import com.ebrms.catalog.CatalogDtos.StationResponse;
import java.util.List;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/stations")
public class StationController {

    private final StationService stationService;

    public StationController(StationService stationService) {
        this.stationService = stationService;
    }

    @GetMapping
    public List<StationResponse> list() {
        return stationService.listActive();
    }

    @GetMapping("/{id}")
    public StationResponse get(@PathVariable Long id) {
        return stationService.get(id);
    }
}
