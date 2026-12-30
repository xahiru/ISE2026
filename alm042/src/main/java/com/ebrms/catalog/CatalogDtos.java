package com.ebrms.catalog;

import com.ebrms.bicycle.Bicycle;
import com.ebrms.station.Station;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;

public final class CatalogDtos {

    private CatalogDtos() {
    }

    public record StationRequest(
            @NotBlank @Size(max = 100) String name,
            @NotBlank @Size(max = 255) String address,
            @NotNull @Min(1) Integer capacity) {
    }

    public record StationStatusRequest(@NotNull Station.Status status) {
    }

    public record StationResponse(
            Long id,
            String name,
            String address,
            Integer capacity,
            String status) {

        public static StationResponse from(Station station) {
            return new StationResponse(
                    station.getId(),
                    station.getName(),
                    station.getAddress(),
                    station.getCapacity(),
                    station.getStatus().name());
        }
    }

    public record BicycleRequest(
            @NotBlank @Size(max = 50) String code,
            @NotBlank @Size(max = 100) String model,
            @NotNull Long stationId) {
    }

    public record BicycleStatusRequest(@NotNull Bicycle.Status status) {
    }

    public record BicycleResponse(
            Long id,
            String code,
            String model,
            Long stationId,
            String stationName,
            String status) {

        public static BicycleResponse from(Bicycle bicycle) {
            return new BicycleResponse(
                    bicycle.getId(),
                    bicycle.getCode(),
                    bicycle.getModel(),
                    bicycle.getStation().getId(),
                    bicycle.getStation().getName(),
                    bicycle.getStatus().name());
        }
    }
}
