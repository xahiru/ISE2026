"""Simulated Map/GPS Service (external actor in the diagrams).
It never calls the internet. It turns two coordinates into a distance in km
using the haversine formula (straight-line distance over the Earth's surface)."""
import math

EARTH_RADIUS_KM = 6371.0


class MapServiceError(Exception):
    """Raised when coordinates are missing or impossible (use case UC-01, E1)."""


def _check_coordinate(lat, lng):
    try:
        lat, lng = float(lat), float(lng)
    except (TypeError, ValueError):
        raise MapServiceError("Coordinates must be numbers.")
    if not (-90 <= lat <= 90 and -180 <= lng <= 180):
        raise MapServiceError("Coordinates are outside the valid range.")
    return lat, lng


def get_distance(lat1, lng1, lat2, lng2):
    """Return the distance in km, rounded to 2 decimals (matches rides.distance_km)."""
    lat1, lng1 = _check_coordinate(lat1, lng1)
    lat2, lng2 = _check_coordinate(lat2, lng2)

    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lng2 - lng1)

    a = (math.sin(d_phi / 2) ** 2
         + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2)
    km = 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(a))
    return round(km, 2)
