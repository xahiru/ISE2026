"""Driver availability and earnings (FR-13, FR-18)."""
from app.db import transaction, fetch_one, fetch_all
from app.services.matching import get_pending_offer, reject_offer, OfferError


class DriverError(Exception):
    """A driver rule was broken. The message is safe to show."""


def get_driver(user_id):
    return fetch_one("SELECT user_id, vehicle_plate, vehicle_model, approval_status, "
                     "driver_status, current_lat, current_lng FROM drivers WHERE user_id = %s",
                     (user_id,))


def go_online(user_id, place_id):
    """OFFLINE -> ONLINE_AVAILABLE at a chosen (simulated) location (FR-13, FR-20)."""
    place = fetch_one("SELECT lat, lng FROM places WHERE id = %s", (place_id,))
    if place is None:
        raise DriverError("Please choose your current location.")
    with transaction() as cur:
        cur.execute("SELECT approval_status, driver_status FROM drivers "
                    "WHERE user_id = %s FOR UPDATE", (user_id,))
        d = cur.fetchone()
        if d["approval_status"] != "APPROVED":
            raise DriverError("An administrator must approve your account before you can go online.")
        if d["driver_status"] == "ON_TRIP":
            raise DriverError("You cannot change status during a trip.")
        cur.execute("UPDATE drivers SET driver_status = 'ONLINE_AVAILABLE', "
                    "current_lat = %s, current_lng = %s WHERE user_id = %s",
                    (place["lat"], place["lng"], user_id))


def go_offline(user_id):
    """ONLINE_AVAILABLE -> OFFLINE. A waiting offer is rejected first."""
    pending = get_pending_offer(user_id)
    if pending:
        try:
            reject_offer(user_id, pending["ride_id"])
        except OfferError:
            pass
    with transaction() as cur:
        cur.execute("SELECT driver_status FROM drivers WHERE user_id = %s FOR UPDATE", (user_id,))
        d = cur.fetchone()
        if d["driver_status"] == "ON_TRIP":
            raise DriverError("You cannot go offline during a trip.")
        cur.execute("UPDATE drivers SET driver_status = 'OFFLINE' WHERE user_id = %s", (user_id,))


def get_earnings(driver_id):
    """FR-18: today, this week (Monday start) and total, at the 80% share."""
    totals = fetch_one(
        "SELECT COALESCE(SUM(amount),0) AS total, "
        "  COALESCE(SUM(CASE WHEN DATE(created_at) = CURDATE() THEN amount END),0) AS today, "
        "  COALESCE(SUM(CASE WHEN YEARWEEK(created_at,1) = YEARWEEK(NOW(),1) THEN amount END),0) AS week, "
        "  COUNT(*) AS trips FROM driver_earnings WHERE driver_id = %s", (driver_id,))
    recent = fetch_all(
        "SELECT e.created_at, e.amount, r.pickup_name, r.dest_name, r.final_fare "
        "FROM driver_earnings e JOIN rides r ON r.id = e.ride_id "
        "WHERE e.driver_id = %s ORDER BY e.id DESC LIMIT 20", (driver_id,))
    return totals, recent
