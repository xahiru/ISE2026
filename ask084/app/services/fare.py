"""Fare calculation (FR-05, BR-01).
fare = base fee + (distance in km x rate per km), rounded to 2 decimals.
Money uses Decimal, not float, so cents are exact."""
from decimal import Decimal, ROUND_HALF_UP
from app.db import fetch_one
from app.services.map_service import get_distance

TWO_PLACES = Decimal("0.01")


def calculate_fare(distance_km, base_fee, rate_per_km):
    """Pure function: no database, easy to test. Returns a Decimal like Decimal('31.00')."""
    distance = Decimal(str(distance_km))
    base = Decimal(str(base_fee))
    rate = Decimal(str(rate_per_km))
    if distance < 0:
        raise ValueError("Distance cannot be negative.")
    return (base + distance * rate).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def get_fare_settings():
    """Read the newest fare settings row (FR-22 will add new rows)."""
    row = fetch_one("SELECT id, base_fee, rate_per_km FROM fare_settings "
                    "ORDER BY id DESC LIMIT 1")
    if row is None:
        raise RuntimeError("No fare settings found. Run sql/seed.sql.")
    return row


def estimate_fare(pickup, destination):
    """pickup and destination are dicts with 'lat' and 'lng'.
    Returns a dict with the distance, the settings used and the fare."""
    distance = get_distance(pickup["lat"], pickup["lng"],
                            destination["lat"], destination["lng"])
    settings = get_fare_settings()
    fare = calculate_fare(distance, settings["base_fee"], settings["rate_per_km"])
    return {
        "distance_km": distance,
        "base_fee": settings["base_fee"],
        "rate_per_km": settings["rate_per_km"],
        "fare": fare,
    }
