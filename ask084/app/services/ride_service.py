"""Ride logic for passengers and drivers: request, cancel, start, complete, rate, history.
Routes call these functions; they contain no HTML."""
from decimal import Decimal, ROUND_HALF_UP
import mysql.connector
from app.config import Config
from app.db import transaction, fetch_one, fetch_all
from app.services.fare import calculate_fare, get_fare_settings
from app.services.map_service import get_distance, MapServiceError
from app.services.matching import offer_next_driver
from app.services.ride_state import (change_state, can_transition, InvalidTransition,
                                     ACTIVE_STATES, CANCELLABLE_STATES, NOW)

TWO_PLACES = Decimal("0.01")


class RideError(Exception):
    """A rule was broken. The message is safe to show to the user."""


# ---------- small pure functions (easy to unit test) ----------

def cancellation_fee_for(status, seconds_since_matched):
    """BR-05: free while REQUESTED, or within 2 minutes of MATCHED. Otherwise 5.00."""
    if status == "REQUESTED":
        return Decimal("0.00")
    if seconds_since_matched is not None and seconds_since_matched <= Config.FREE_CANCEL_MINUTES * 60:
        return Decimal("0.00")
    return Decimal(str(Config.CANCELLATION_FEE)).quantize(TWO_PLACES)


def driver_share(fare):
    """BR-06: the driver keeps 80% of the fare, rounded to 2 decimals."""
    return (Decimal(str(fare)) * Decimal(str(Config.DRIVER_SHARE))).quantize(
        TWO_PLACES, rounding=ROUND_HALF_UP)


# ---------- passenger: request ----------

def get_active_ride(passenger_id):
    marks = ",".join(["%s"] * len(ACTIVE_STATES))
    return fetch_one(f"SELECT id, status FROM rides WHERE passenger_id = %s "
                     f"AND status IN ({marks}) ORDER BY id DESC LIMIT 1",
                     (passenger_id, *ACTIVE_STATES))


def create_ride(passenger_id, pickup_id, dest_id):
    """UC-01 steps 4-6: create the ride (REQUESTED) and offer it to the nearest driver."""
    if str(pickup_id) == str(dest_id):
        raise RideError("Choose different places for pickup and destination.")
    pickup = fetch_one("SELECT name, lat, lng FROM places WHERE id = %s", (pickup_id,))
    dest = fetch_one("SELECT name, lat, lng FROM places WHERE id = %s", (dest_id,))
    if pickup is None or dest is None:
        raise RideError("Please choose both places from the list.")
    try:
        distance = get_distance(pickup["lat"], pickup["lng"], dest["lat"], dest["lng"])
    except MapServiceError:
        raise RideError("Distance unavailable, try again.")           # UC-01 E1
    settings = get_fare_settings()
    fare = calculate_fare(distance, settings["base_fee"], settings["rate_per_km"])

    with transaction() as cur:
        # Lock this passenger's row so two quick clicks cannot make two rides (FR-24)
        cur.execute("SELECT id FROM users WHERE id = %s FOR UPDATE", (passenger_id,))
        marks = ",".join(["%s"] * len(ACTIVE_STATES))
        cur.execute(f"SELECT COUNT(*) AS n FROM rides WHERE passenger_id = %s "
                    f"AND status IN ({marks})", (passenger_id, *ACTIVE_STATES))
        if cur.fetchone()["n"] > 0:                                    # BR-09, UC-01 E3
            raise RideError("You already have an active ride.")
        cur.execute("SELECT COUNT(*) AS n FROM rides WHERE passenger_id = %s "
                    "AND payment_status = 'PAYMENT_FAILED'", (passenger_id,))
        if cur.fetchone()["n"] > 0:                                    # UC-04 E2
            raise RideError("A previous payment failed. Please contact support "
                            "before booking a new ride.")

        cur.execute(
            "INSERT INTO rides (passenger_id, pickup_name, pickup_lat, pickup_lng, "
            "  dest_name, dest_lat, dest_lng, distance_km, base_fee_used, rate_used, "
            "  estimated_fare) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
            (passenger_id, pickup["name"], pickup["lat"], pickup["lng"],
             dest["name"], dest["lat"], dest["lng"], distance,
             settings["base_fee"], settings["rate_per_km"], fare))
        ride_id = cur.lastrowid
        cur.execute("INSERT INTO ride_status_log (ride_id, old_status, new_status) "
                    "VALUES (%s, NULL, 'REQUESTED')", (ride_id,))
        offer_next_driver(cur, ride_id)        # may OFFER, or CANCEL if no driver is near
    return ride_id


# ---------- passenger: view ----------

def get_ride_for_passenger(ride_id, passenger_id):
    """Ride details with driver info and driver's average rating (FR-07)."""
    return fetch_one(
        "SELECT r.*, u.name AS driver_name, d.vehicle_plate, d.vehicle_model, "
        "       d.current_lat AS driver_lat, d.current_lng AS driver_lng, "
        "       (SELECT ROUND(AVG(stars), 1) FROM ratings WHERE driver_id = r.driver_id) AS driver_rating, "
        "       (SELECT stars FROM ratings WHERE ride_id = r.id) AS my_stars, "
        "       TIMESTAMPDIFF(SECOND, r.matched_at, NOW()) AS seconds_since_matched "
        "FROM rides r LEFT JOIN users u ON u.id = r.driver_id "
        "LEFT JOIN drivers d ON d.user_id = r.driver_id "
        "WHERE r.id = %s AND r.passenger_id = %s", (ride_id, passenger_id))


def get_unpaid_rides(passenger_id):
    return fetch_all("SELECT id, final_fare, payment_status, pickup_name, dest_name FROM rides "
                     "WHERE passenger_id = %s AND status = 'COMPLETED' "
                     "AND payment_status IN ('UNPAID','PAYMENT_FAILED') ORDER BY id DESC",
                     (passenger_id,))


def get_history(passenger_id):
    """FR-12: newest first."""
    return fetch_all(
        "SELECT r.id, r.requested_at, r.pickup_name, r.dest_name, r.status, r.payment_status, "
        "       r.estimated_fare, r.final_fare, r.cancellation_fee, r.cancel_reason, "
        "       (SELECT stars FROM ratings WHERE ride_id = r.id) AS stars "
        "FROM rides r WHERE r.passenger_id = %s ORDER BY r.requested_at DESC, r.id DESC",
        (passenger_id,))


# ---------- passenger: cancel ----------

def cancel_ride(ride_id, passenger_id, accept_fee=False):
    """UC-03. Returns {'result': 'CANCELLED', 'fee': Decimal}
    or {'result': 'FEE_REQUIRED', 'fee': Decimal} when the passenger must confirm the fee."""
    with transaction() as cur:
        cur.execute("SELECT status, driver_id, passenger_id, "
                    "       TIMESTAMPDIFF(SECOND, matched_at, NOW()) AS since_matched "
                    "FROM rides WHERE id = %s FOR UPDATE", (ride_id,))
        ride = cur.fetchone()
        if ride is None or ride["passenger_id"] != passenger_id:
            raise RideError("Ride not found.")
        if ride["status"] not in CANCELLABLE_STATES:
            if ride["status"] == "IN_PROGRESS":                        # UC-03 E1
                raise RideError("Cannot cancel a ride in progress.")
            raise RideError(f"This ride is already {ride['status']}.")

        fee = cancellation_fee_for(ride["status"], ride["since_matched"])
        if fee > 0 and not accept_fee:                                 # UC-03 A1
            return {"result": "FEE_REQUIRED", "fee": fee}

        change_state(cur, ride_id, "CANCELLED", cancel_reason="PASSENGER_CANCELLED",
                     cancellation_fee=fee)
        # close any offer still waiting for an answer
        cur.execute("UPDATE ride_offers SET response = 'TIMEOUT' "
                    "WHERE ride_id = %s AND response = 'PENDING'", (ride_id,))
        if ride["driver_id"]:                                          # free the driver
            cur.execute("UPDATE drivers SET driver_status = 'ONLINE_AVAILABLE' "
                        "WHERE user_id = %s AND driver_status = 'ON_TRIP'", (ride["driver_id"],))
    return {"result": "CANCELLED", "fee": fee}


# ---------- passenger: rate ----------

def rate_driver(ride_id, passenger_id, stars):
    """UC-08: 1-5 stars, once per ride, only after payment (BR-08)."""
    try:
        stars = int(stars)
    except (TypeError, ValueError):
        raise RideError("Please choose a rating from 1 to 5.")
    if not Config.MIN_STARS <= stars <= Config.MAX_STARS:
        raise RideError("Please choose a rating from 1 to 5.")
    try:
        with transaction() as cur:
            cur.execute("SELECT passenger_id, driver_id, status, payment_status "
                        "FROM rides WHERE id = %s FOR UPDATE", (ride_id,))
            ride = cur.fetchone()
            if ride is None or ride["passenger_id"] != passenger_id:
                raise RideError("Ride not found.")
            if ride["status"] != "COMPLETED" or ride["payment_status"] != "PAID":
                raise RideError("You can rate the driver after the ride is completed and paid.")
            cur.execute("INSERT INTO ratings (ride_id, passenger_id, driver_id, stars) "
                        "VALUES (%s,%s,%s,%s)", (ride_id, passenger_id, ride["driver_id"], stars))
    except mysql.connector.IntegrityError:
        raise RideError("You have already rated this ride.")


# ---------- driver: trip ----------

def get_driver_active_ride(driver_id):
    return fetch_one(
        "SELECT r.id, r.status, r.pickup_name, r.dest_name, r.estimated_fare, r.distance_km, "
        "       u.name AS passenger_name "
        "FROM rides r JOIN users u ON u.id = r.passenger_id "
        "WHERE r.driver_id = %s AND r.status IN ('MATCHED','DRIVER_ARRIVING','IN_PROGRESS') "
        "ORDER BY r.id DESC LIMIT 1", (driver_id,))


def start_trip(ride_id, driver_id):
    """UC-02 steps 4-5. Only from DRIVER_ARRIVING (FR-16)."""
    try:
        with transaction() as cur:
            cur.execute("SELECT driver_id FROM rides WHERE id = %s FOR UPDATE", (ride_id,))
            ride = cur.fetchone()
            if ride is None or ride["driver_id"] != driver_id:
                raise RideError("This is not your ride.")
            change_state(cur, ride_id, "IN_PROGRESS", started_at=NOW)
    except InvalidTransition as e:                                     # UC-02 E1
        raise RideError(str(e))


def complete_trip(ride_id, driver_id):
    """UC-02 steps 6-7 / SD-02. One transaction: status, fare, earning and driver state
    are saved together, or none of them (if the save fails the ride stays IN_PROGRESS)."""
    try:
        with transaction() as cur:
            cur.execute("SELECT driver_id, status, pickup_lat, pickup_lng, dest_lat, dest_lng, "
                        "       base_fee_used, rate_used FROM rides WHERE id = %s FOR UPDATE",
                        (ride_id,))
            ride = cur.fetchone()
            if ride is None or ride["driver_id"] != driver_id:
                raise RideError("This is not your ride.")
            if not can_transition(ride["status"], "COMPLETED"):        # validate first
                raise RideError(f"Cannot complete a ride that is {ride['status']}.")

            distance = get_distance(ride["pickup_lat"], ride["pickup_lng"],
                                    ride["dest_lat"], ride["dest_lng"])
            fare = calculate_fare(distance, ride["base_fee_used"], ride["rate_used"])
            earning = driver_share(fare)

            change_state(cur, ride_id, "COMPLETED", final_fare=fare, completed_at=NOW)
            cur.execute("INSERT INTO driver_earnings (ride_id, driver_id, amount) "
                        "VALUES (%s,%s,%s)", (ride_id, driver_id, earning))
            cur.execute("UPDATE drivers SET driver_status = 'ONLINE_AVAILABLE', "
                        "current_lat = %s, current_lng = %s WHERE user_id = %s",
                        (ride["dest_lat"], ride["dest_lng"], driver_id))
    except InvalidTransition as e:
        raise RideError(str(e))
    return {"fare": fare, "earning": earning}
