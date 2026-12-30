package com.ebrms.station;

import com.ebrms.catalog.CatalogDtos.StationRequest;
import com.ebrms.catalog.CatalogDtos.StationResponse;
import com.ebrms.catalog.CatalogDtos.StationStatusRequest;
import com.ebrms.common.ConflictException;
import com.ebrms.common.ResourceNotFoundException;
import java.util.List;
import org.springframework.data.domain.Sort;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class StationService {

    private final StationRepository stationRepository;

    public StationService(StationRepository stationRepository) {
        this.stationRepository = stationRepository;
    }

    @Transactional(readOnly = true)
    public List<StationResponse> listActive() {
        return stationRepository.findAllByStatusOrderByNameAsc(Station.Status.ACTIVE).stream()
                .map(StationResponse::from)
                .toList();
    }

    @Transactional(readOnly = true)
    public List<StationResponse> adminList() {
        return stationRepository.findAll(Sort.by("name")).stream()
                .map(StationResponse::from)
                .toList();
    }

    @Transactional(readOnly = true)
    public StationResponse get(Long id) {
        return StationResponse.from(findStation(id));
    }

    @Transactional
    public StationResponse create(StationRequest request) {
        String name = request.name().trim();
        if (stationRepository.existsByName(name)) {
            throw new ConflictException("Station name is already in use");
        }
        Station station = new Station();
        station.setName(name);
        station.setAddress(request.address().trim());
        station.setCapacity(request.capacity());
        station.setStatus(Station.Status.ACTIVE);
        return StationResponse.from(stationRepository.save(station));
    }

    @Transactional
    public StationResponse update(Long id, StationRequest request) {
        Station station = findStation(id);
        String name = request.name().trim();
        if (!name.equals(station.getName()) && stationRepository.existsByName(name)) {
            throw new ConflictException("Station name is already in use");
        }
        station.setName(name);
        station.setAddress(request.address().trim());
        station.setCapacity(request.capacity());
        return StationResponse.from(stationRepository.save(station));
    }

    @Transactional
    public StationResponse changeStatus(Long id, StationStatusRequest request) {
        Station station = findStation(id);
        station.setStatus(request.status());
        return StationResponse.from(stationRepository.save(station));
    }

    private Station findStation(Long id) {
        return stationRepository.findById(id)
                .orElseThrow(() -> new ResourceNotFoundException("Station not found"));
    }
}
