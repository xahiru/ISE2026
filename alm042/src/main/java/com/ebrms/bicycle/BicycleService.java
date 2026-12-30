package com.ebrms.bicycle;

import com.ebrms.catalog.CatalogDtos.BicycleRequest;
import com.ebrms.catalog.CatalogDtos.BicycleResponse;
import com.ebrms.catalog.CatalogDtos.BicycleStatusRequest;
import com.ebrms.common.BadRequestException;
import com.ebrms.common.ConflictException;
import com.ebrms.common.ResourceNotFoundException;
import com.ebrms.station.Station;
import com.ebrms.station.StationRepository;
import java.util.List;
import org.springframework.data.domain.Sort;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class BicycleService {

    private final BicycleRepository bicycleRepository;
    private final StationRepository stationRepository;

    public BicycleService(BicycleRepository bicycleRepository, StationRepository stationRepository) {
        this.bicycleRepository = bicycleRepository;
        this.stationRepository = stationRepository;
    }

    @Transactional(readOnly = true)
    public List<BicycleResponse> listAvailable(Long stationId) {
        List<Bicycle> bicycles = stationId == null
                ? bicycleRepository.findAllByStatusOrderByCodeAsc(Bicycle.Status.AVAILABLE)
                : bicycleRepository.findAllByStationIdAndStatusOrderByCodeAsc(stationId, Bicycle.Status.AVAILABLE);
        return bicycles.stream().map(BicycleResponse::from).toList();
    }

    @Transactional(readOnly = true)
    public BicycleResponse get(Long id) {
        return BicycleResponse.from(findBicycle(id));
    }

    @Transactional(readOnly = true)
    public List<BicycleResponse> adminList(Bicycle.Status status, Long stationId) {
        return bicycleRepository.findAll(Sort.by("code")).stream()
                .filter(bicycle -> status == null || bicycle.getStatus() == status)
                .filter(bicycle -> stationId == null || bicycle.getStation().getId().equals(stationId))
                .map(BicycleResponse::from)
                .toList();
    }

    @Transactional
    public BicycleResponse create(BicycleRequest request) {
        String code = request.code().trim();
        if (bicycleRepository.existsByCode(code)) {
            throw new ConflictException("Bicycle code is already in use");
        }
        Bicycle bicycle = new Bicycle();
        bicycle.setCode(code);
        bicycle.setModel(request.model().trim());
        bicycle.setStation(findStation(request.stationId()));
        bicycle.setStatus(Bicycle.Status.AVAILABLE);
        return BicycleResponse.from(bicycleRepository.save(bicycle));
    }

    @Transactional
    public BicycleResponse update(Long id, BicycleRequest request) {
        Bicycle bicycle = findBicycle(id);
        String code = request.code().trim();
        if (!code.equals(bicycle.getCode()) && bicycleRepository.existsByCode(code)) {
            throw new ConflictException("Bicycle code is already in use");
        }
        bicycle.setCode(code);
        bicycle.setModel(request.model().trim());
        bicycle.setStation(findStation(request.stationId()));
        return BicycleResponse.from(bicycleRepository.save(bicycle));
    }

    @Transactional
    public BicycleResponse changeStatus(Long id, BicycleStatusRequest request) {
        Bicycle bicycle = findBicycle(id);
        bicycle.setStatus(request.status());
        return BicycleResponse.from(bicycleRepository.save(bicycle));
    }

    private Bicycle findBicycle(Long id) {
        return bicycleRepository.findById(id)
                .orElseThrow(() -> new ResourceNotFoundException("Bicycle not found"));
    }

    private Station findStation(Long id) {
        Station station = stationRepository.findById(id)
                .orElseThrow(() -> new ResourceNotFoundException("Station not found"));
        if (station.getStatus() != Station.Status.ACTIVE) {
            throw new BadRequestException("Station is not active");
        }
        return station;
    }
}
