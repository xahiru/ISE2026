"""Simulated driver tracking (FR-08, optional step 11).
After MATCHED the driver 'drives' in a straight line from their last position to the
pickup point, taking SIM_ARRIVAL_SECONDS. The page reloads every 3 seconds."""
from app.config import Config
from app.services.map_service import get_distance


def driver_position(driver_lat, driver_lng, pickup_lat, pickup_lng, seconds_since_matched,
                    travel_seconds=None):
    """Return the simulated position and how far is left."""
    travel_seconds = travel_seconds or Config.SIM_ARRIVAL_SECONDS
    seconds = max(0, seconds_since_matched or 0)
    fraction = min(1.0, seconds / travel_seconds)
    lat = float(driver_lat) + (float(pickup_lat) - float(driver_lat)) * fraction
    lng = float(driver_lng) + (float(pickup_lng) - float(driver_lng)) * fraction
    remaining_km = get_distance(lat, lng, pickup_lat, pickup_lng)
    return {
        "lat": round(lat, 5),
        "lng": round(lng, 5),
        "percent": round(fraction * 100),
        "remaining_km": remaining_km,
        "eta_seconds": max(0, round(travel_seconds - seconds)),
        "arrived": fraction >= 1.0,
    }
